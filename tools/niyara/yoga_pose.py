"""Поза «колени — грудь — подбородок» на нашей модели (_hunt18b: тело, голова, стопы Reom, кожа, каре).
Скелет Female hunter ставится в ту же стоячую позу и масштаб, что и при сборке тела (hunter_body.py), его кости DEF
переносятся в новый скелет ny_rig (покой = наша стоячая модель); голове и стопам Reom назначаются веса.
Поза задаётся управляющими костями Rigify, затем мягкие ткани и каре — равновесие под весом (параметры как в игре),
упор в пол. python yoga_pose.py -- in.blend out.blend"""
import bpy, sys, os, math, numpy as np, bmesh
from mathutils import Vector, Matrix, Quaternion
from mathutils.kdtree import KDTree
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d)); a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=S + "ext_hunter/hunter.blend", load_ui=False); sc = bpy.context.scene
rig = bpy.data.objects["rig"]; body = bpy.data.objects["Body"]; pb = rig.pose.bones
for nm in [o.name for o in bpy.data.objects if o.type == 'MESH' and o.name != "Body"]: bpy.data.objects.remove(bpy.data.objects[nm])
upd = lambda: bpy.context.view_layer.update()
def wm(b): return rig.matrix_world @ b.matrix
def setw(b, W): b.matrix = rig.matrix_world.inverted() @ W; upd()
def rot_about(b, q, piv=None):                                          # повернуть кость в мире кватернионом q вокруг piv (по умолчанию — её начало)
    M = wm(b); h = M.translation if piv is None else piv
    setw(b, Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ M)
def setdir(b, want):
    M = wm(b); d = (M.to_3x3() @ Vector((0, 1, 0))).normalized(); rot_about(b, d.rotation_difference(Vector(want).normalized()))
# ---- стоячая поза — как в hunter_body.py (параметры сборки _hunt18)
for side in ("L", "R"): pb["upper_arm_parent." + side]["IK_FK"] = 1.0; pb["thigh_parent." + side]["IK_FK"] = 1.0
upd()
for side, sg in (("L", 1), ("R", -1)):
    setdir(pb["upper_arm_fk." + side], (sg * 0.23, 0.02, -1.0)); setdir(pb["forearm_fk." + side], (sg * 0.22, 0.04, -1.0))
for side, sg in (("L", 1), ("R", -1)):
    for bn, ox in (("thigh_fk.", -0.10), ("shin_fk.", -0.095)): setdir(pb[bn + side], (sg * ox, 0.0, -1.0))
for m in body.modifiers:
    if m.type in ('MASK', 'SUBSURF'): m.show_viewport = False
dg = bpy.context.evaluated_depsgraph_get(); me0 = bpy.data.meshes.new_from_object(body.evaluated_get(dg))
zfoot_b = min(v.co.z for v in me0.vertices); s = E("SC", 1.045); zfo = 0.03743019327521324; dy = E("DY", 0.0764)
T = Matrix.Translation((0, dy, zfo)) @ Matrix.Scale(s, 4) @ Matrix.Translation((0, 0, -zfoot_b))
rig.matrix_world = T @ rig.matrix_world; upd(); print("масштаб %.3f, низ стоп %.3f" % (s, zfoot_b))
defs = [b.name for b in rig.data.bones if b.use_deform]
def defmats(): return {n: (rig.matrix_world @ pb[n].matrix).copy() for n in defs}, {n: ((rig.matrix_world @ pb[n].head).copy(), (rig.matrix_world @ pb[n].tail).copy()) for n in defs}
Mst, HTst = defmats()
stand_foot = {sd: wm(pb["foot_fk." + sd]).to_3x3().normalized() for sd in "LR"}
stand_hand = {sd: wm(pb["hand_fk." + sd]).to_3x3().normalized() for sd in "LR"}
# ---- поза йоги
X = Vector((1, 0, 0))
rot_about(pb["torso"], Quaternion(X, math.radians(E("PITCH", 135))))          # корпус вперёд-вниз вокруг таза
if E("HIPP", 0): rot_about(pb["hips"], Quaternion(X, math.radians(E("HIPP", 0))))
if E("CHP", 0): rot_about(pb["chest"], Quaternion(X, math.radians(E("CHP", 0))))
for side, sg in (("L", 1), ("R", -1)):
    setdir(pb["thigh_fk." + side], (sg * E("TX", 0.08), E("TY", 0.0), -1.0))             # бёдра отвесно
    setdir(pb["shin_fk." + side], (sg * E("SX", 0.0), 1.0, E("SZ", -0.02)))               # голени назад по полу
    fb = pb["foot_fk." + side]; h = wm(fb).translation                                     # стопа: подъём на полу, пальцы назад
    R = Matrix.Rotation(math.radians(E("FPHI", 180)), 3, 'X') @ stand_foot[side]
    setw(fb, Matrix.Translation(h) @ (R * s).to_4x4() if False else Matrix.Translation(h) @ Matrix.Diagonal((1, 1, 1)).to_4x4() @ (R.to_4x4() @ Matrix.Scale(s, 4)))
    tb = pb["toe_fk." + side]; setdir(tb, wm(fb).to_3x3() @ Vector((0, 1, 0)) * 0 + (wm(tb).to_3x3() @ Vector((0, 1, 0))))
# шея и голова: взгляд вперёд, подбородок вниз к полу
setdir(pb["neck"], (0, -1.0, E("NZ", 0.35)))
setdir(pb["head"], (0, -E("HY", 0.45), 1.0))
# колени на полу: пол — ниже коленного сустава на радиус колена
kz = min(wm(pb["shin_fk." + sd]).translation.z for sd in "LR"); FL = kz - E("KR", 0.052) * s
# руки: локти назад-вверх, кисти на полу под плечами (два звена, решение по длинам)
for side, sg in (("L", 1), ("R", -1)):
    ua, fa, hd = pb["upper_arm_fk." + side], pb["forearm_fk." + side], pb["hand_fk." + side]
    Sh = wm(ua).translation; la = (wm(fa).translation - Sh).length; lb = (wm(hd).translation - wm(fa).translation).length
    W = Vector((Sh.x + sg * E("WX", 0.04), Sh.y + E("WY", 0.06), FL + E("WZ", 0.035) * s))
    D = W - Sh; dl = min(D.length, la + lb - 1e-4); u = D.normalized()
    ca = (la * la + dl * dl - lb * lb) / (2 * la * dl); ca = max(-1, min(1, ca)); sa = math.sqrt(1 - ca * ca)
    pole = Vector((sg * E("PX", 0.5), E("PY", 1.0), E("PZ", 0.6))); pv = (pole - u * pole.dot(u)).normalized()
    El = Sh + u * (la * ca) + pv * (la * sa)
    setdir(ua, El - Sh); setdir(fa, W - wm(fa).translation)
    xr = stand_hand[side].col[0].normalized(); medial = Vector((-sg, 0, 0)); ps = 1.0 if xr.dot(medial) > 0 else -1.0
    xw = Vector((0, 0, -1)) * ps; yw = Vector((0, -1, E("HTILT", 0.0))).normalized(); zw = xw.cross(yw).normalized(); yw = zw.cross(xw)
    Rh = Matrix((xw, yw, zw)).transposed(); setw(hd, Matrix.Translation(wm(hd).translation) @ Rh.to_4x4() @ Matrix.Scale(s, 4))
    print("рука %s: плечо %.3f, кисть цель z %.3f, локоть z %.3f" % (side, Sh.z, W.z, El.z))
Myo, HTyo = defmats()
# ---- наша модель
bpy.data.objects.remove(body); bpy.data.meshes.remove(me0)
with bpy.data.libraries.load(a[0]) as (src, dst): dst.objects = [n for n in src.objects if n in ("body_hunter", "hair_bob", "Camera", "Area_Main", "Point.001", "Point.002", "Point.003")]
for o in dst.objects: sc.collection.objects.link(o)
bo = bpy.data.objects["body_hunter"]; hair = bpy.data.objects["hair_bob"]; me = bo.data
co = np.array([v.co[:] for v in me.vertices]); N = len(co)
gi = {g.index: g.name for g in bo.vertex_groups}
nw = np.array([sum(1 for g in v.groups if gi[g.group].startswith("DEF") and g.weight > 1e-4) for v in me.vertices])
un = nw == 0; ZO = 1.559
wtd = np.where(~un)[0]; kd = KDTree(len(wtd))
for k, i in enumerate(wtd): kd.insert(co[i], k)
kd.balance()
def vg(n):
    return bo.vertex_groups[n] if n in bo.vertex_groups else bo.vertex_groups.new(name=n)
def near_w(p):
    res = kd.find_n(Vector(p), 6); acc = {}; tw = 0
    for _, k, d in res:
        w0 = 1 / (d + 1e-4) ** 2; tw += w0
        for g in me.vertices[int(wtd[k])].groups:
            nm = gi[g.group]
            if nm.startswith("DEF"): acc[nm] = acc.get(nm, 0) + w0 * g.weight
    return {k_: v_ / tw for k_, v_ in acc.items()}
def segd(p, h, t):
    v = t - h; u = max(0, min(1, (p - h).dot(v) / v.length_squared)); return (p - (h + v * u)).length
nh = nf = 0
for i in np.where(un)[0]:
    p = Vector(co[i])
    if p.z > 1.0:                                                     # голова
        tt = max(0, min(1, (p.z - ZO) / E("HB", 0.018))); tt = tt * tt * (3 - 2 * tt); w = {"DEF-spine.006": tt}
        if tt < 1:
            for k_, v_ in near_w(p).items(): w[k_] = w.get(k_, 0) + (1 - tt) * v_
        nh += 1
    else:                                                             # стопы Reom: по расстоянию до костей голени, стопы, пальцев
        sd = "L" if p.x > 0 else "R"; w = {"DEF-foot." + sd: 1.0}         # стопа жёстко на кости стопы (кость стопы скелета идёт круто вниз — по ней не делим)
        za = HTst["DEF-foot." + sd][0].z; tt = max(0, min(1, (za + 0.03 - p.z) / 0.05)); tt = tt * tt * (3 - 2 * tt)
        if tt < 1:
            nw_ = near_w(p); w = {k_: tt * w.get(k_, 0) + (1 - tt) * nw_.get(k_, 0) for k_ in set(w) | set(nw_)}
        nf += 1
    for k_, v_ in w.items():
        if v_ > 1e-4: vg(k_).add([int(i)], v_, 'REPLACE')
print("веса: голова %d вершин, стопы %d вершин" % (nh, nf))
# ---- плавный сгиб: веса сглажены в полосе пахов, подмышек и между бёдрами (кожа сгибается без заломов)
if E("WSM", 12) > 0:
    gnames = [g.name for g in bo.vertex_groups if g.name.startswith("DEF")]; gidx = {bo.vertex_groups[n].index: k for k, n in enumerate(gnames)}
    W = np.zeros((N, len(gnames)), np.float32)
    for v in me.vertices:
        for g in v.groups:
            if g.group in gidx: W[v.index, gidx[g.group]] = g.weight
    W /= W.sum(1, keepdims=True) + 1e-9
    def catn(n):
        sd = 1 if n.endswith(".L") or ".L." in n else 2
        if any(k in n for k in ("upper_arm", "forearm", "hand", "f_", "thumb", "palm")): return sd
        if any(k in n for k in ("thigh", "shin", "foot", "toe")): return 2 + sd
        return 0
    gc = np.array([catn(n) for n in gnames]); cw = np.zeros((N, 5)); 
    for k in range(5): cw[:, k] = W[:, gc == k].sum(1)
    c0 = cw.argmax(1); adj0 = {}
    for e in me.edges:
        x_, y_ = e.vertices; adj0.setdefault(x_, set()).add(y_); adj0.setdefault(y_, set()).add(x_)
    seed = set()
    for e in me.edges:
        x_, y_ = e.vertices
        if c0[x_] != c0[y_] and not ({c0[x_], c0[y_]} <= {1, 0} and co[x_, 2] > 1.5): seed |= {x_, y_}
    band = set(seed)
    for _ in range(int(E("WBAND", 5))):
        b2 = set(band)
        for vv in band: b2 |= adj0.get(vv, set())
        band = b2
    band = np.array(sorted(band)); nb0 = [np.array(sorted(adj0.get(i, ()))) for i in band]
    for _ in range(int(E("WSM", 12))):
        W[band] = 0.5 * W[band] + 0.5 * np.array([W[n_].mean(0) for n_ in nb0])
    W /= W.sum(1, keepdims=True) + 1e-9
    for k, n in enumerate(gnames):
        vgx = bo.vertex_groups[n]; nz = np.where(W[band, k] > 1e-4)[0]
        vgx.remove([int(i) for i in band])
        for i in nz: vgx.add([int(band[i])], float(W[band[i], k]), 'REPLACE')
    print("веса сглажены в полосе сгибов: вершин %d" % len(band))
# ---- скелет ny_rig: покой = наша стоячая модель
used = set(g.name for g in bo.vertex_groups if g.name in Mst)
ad = bpy.data.armatures.new("ny_rig"); ar = bpy.data.objects.new("ny_rig", ad); sc.collection.objects.link(ar)
bpy.context.view_layer.objects.active = ar; ar.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
for n in sorted(used):
    eb = ad.edit_bones.new(n); h, t = HTst[n]; eb.head = h; eb.tail = t; eb.align_roll(Mst[n].to_3x3().col[2])
bpy.ops.object.mode_set(mode='OBJECT')
for n in used:
    Mn = Myo[n].to_3x3().normalized().to_4x4(); Mn.translation = Myo[n].translation
    ar.pose.bones[n].matrix = Mn
upd()
for m in list(bo.modifiers): bo.modifiers.remove(m)
am = bo.modifiers.new("arm", 'ARMATURE'); am.object = ar; am.use_deform_preserve_volume = bool(E("DQS", 1))
if E("CSI", 20) > 0 and E("WSM", 12) > 0:                           # складки сгибов: сглаживание деформации относительно стоячей модели
    fb = bo.vertex_groups.new(name="fold_band"); ring_ = {int(i): 0 for i in seed}; front = set(ring_)
    RW = int(E("CSW", 7))
    for r_ in range(1, RW + 1):
        nf_ = set()
        for vv in front:
            for u_ in adj0.get(vv, ()):
                if u_ not in ring_: ring_[u_] = r_; nf_.add(u_)
        front = nf_
    for vv, r_ in ring_.items():
        t_ = 1 - r_ / (RW + 1); fb.add([vv], float(t_ * t_ * (3 - 2 * t_)) if r_ > 1 else 1.0, 'REPLACE')
    cs = bo.modifiers.new("fold", 'CORRECTIVE_SMOOTH'); cs.vertex_group = "fold_band"; cs.iterations = int(E("CSI", 20)); cs.factor = E("CSF", 1.0)
    cs.smooth_type = 'LENGTH_WEIGHTED'; cs.rest_source = 'ORCO'; cs.use_only_smooth = False; cs.use_pin_boundary = False
    print("складки сгибов: сглаживание деформации, полоса %d вершин, %d итераций" % (len(ring_), cs.iterations))
# каре — жёстко с головой
Kh = (ar.matrix_world @ ar.pose.bones["DEF-spine.006"].matrix) @ (ar.matrix_world @ ar.data.bones["DEF-spine.006"].matrix_local).inverted()
for nm in ("rig", "metarig"):
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
for o in [o for o in bpy.data.objects if o.name.startswith("WGT")]: bpy.data.objects.remove(o)
dg = bpy.context.evaluated_depsgraph_get(); pm = bpy.data.meshes.new_from_object(bo.evaluated_get(dg))
P = np.array([v.co[:] for v in pm.vertices]) if not E("REST", 0) else co.copy(); hc = np.array([v.co[:] for v in hair.data.vertices])
hc = np.array([(Kh @ Vector(p))[:] for p in hc])
# ---- мягкие ткани: равновесие пружин под весом (те же частоты и пределы хода, что у персонажей в игре — SOFT_F)
G = 9.81
def Rbone(n): return (Myo[n].to_3x3().normalized() @ Mst[n].to_3x3().normalized().inverted())
def soft_w(names):
    w = np.zeros(N)
    for n in names:
        if n in bo.vertex_groups:
            gidx = bo.vertex_groups[n].index
            for v in me.vertices:
                for g in v.groups:
                    if g.group == gidx: w[v.index] = max(w[v.index], g.weight)
    return w
down = Vector((0, 0, -1)); SOFT = []
CN = co  # координаты покоя
# грудь: веса групп груди; живот: перед корпуса ниже рёбер; ягодицы: зад таза
wbr = soft_w(["DEF-breast.L", "DEF-breast.R"])
nav = 1.06; bel = np.clip(-(co[:, 1] - 0.0) / 0.06, 0, 1) * np.clip((co[:, 2] - (nav - 0.14)) / 0.06, 0, 1) * np.clip((nav + 0.12 - co[:, 2]) / 0.08, 0, 1) * np.clip((0.15 - np.abs(co[:, 0])) / 0.05, 0, 1)
glu = np.clip((co[:, 1] - 0.10) / 0.06, 0, 1) * np.clip((co[:, 2] - 0.80) / 0.06, 0, 1) * np.clip((1.02 - co[:, 2]) / 0.06, 0, 1) * np.clip((0.19 - np.abs(co[:, 0])) / 0.05, 0, 1)
for nm, w, par, f, lim, sc_ in (("грудь", wbr, "DEF-spine.003", 3.2, 0.060, E("SBR", 0.55)), ("живот", bel, "DEF-spine.001", 3.6, 0.036, E("SBE", 0.6)), ("ягодицы", glu, "DEF-spine", 3.8, 0.054, E("SGL", 0.5))):
    R = Rbone(par); g0w = R @ down                                  # куда теперь смотрит «вниз тела в покое»
    x = (down - g0w) * G / (2 * math.pi * f) ** 2; xl = x.length; vis = x * (lim * math.tanh(xl / lim) / xl) if xl > 1e-6 else x
    d = np.array(vis[:]) * sc_; P += w[:, None] * d[None, :]
    print("мягкие ткани %s: смещение к отвесу %.1f мм (макс. по поверхности)" % (nm, np.linalg.norm(d) * 1e3))
# ---- контакт частей тела: мягкие ткани вдавливаются друг в друга, не проходя насквозь (подмышки, живот о бёдра, бёдра друг о друга)
from mathutils.bvhtree import BVHTree as BT
cat = np.zeros(N, dtype=int)            # 0 корпус/голова, 1/2 рука L/R, 3/4 нога L/R
vgn = {g.index: g.name for g in bo.vertex_groups}
for v in pm.vertices:
    best = None; bw = 0
    for g in me.vertices[v.index].groups:
        if g.weight > bw: bw = g.weight; best = vgn[g.group]
    if best is None: continue
    sd = 1 if best.endswith(".L") or ".L." in best else 2
    if any(k in best for k in ("upper_arm", "forearm", "hand", "f_", "thumb", "palm")): cat[v.index] = sd
    elif any(k in best for k in ("thigh", "shin", "foot", "toe")): cat[v.index] = 2 + sd
polys = [p.vertices[:] for p in pm.polygons]; adj = {}
for e in pm.edges:
    x_, y_ = e.vertices; adj.setdefault(x_, set()).add(y_); adj.setdefault(y_, set()).add(x_)
pc = np.array([np.bincount(cat[list(p)], minlength=5).argmax() for p in polys])

def nring(vs, k):
    r = set(vs)
    for _ in range(k):
        r2 = set(r)
        for vv in r: r2 |= adj.get(vv, set())
        r = r2
    return r
seam = np.zeros(N, bool)                                     # вершины у границы частей (общая кожа) — их не толкаем
for e in pm.edges:
    x_, y_ = e.vertices
    if cat[x_] != cat[y_]: seam[x_] = seam[y_] = True
seam_r = np.zeros(N, bool); seam_r[list(nring(np.where(seam)[0].tolist(), int(E("SEAMR", 4))))] = True
GAPC = E("GAPC", 0.0008)
for it in range(int(E("CIT", 0))):
    D = np.zeros_like(P); C = np.zeros(N)
    for a_, b_ in ((1, 0), (0, 1), (2, 0), (0, 2), (3, 0), (0, 3), (4, 0), (0, 4), (3, 4), (4, 3)):
        idx = np.where(pc == b_)[0]; tb = BT.FromPolygons([Vector(p) for p in P], [polys[i] for i in idx])
        va = np.where((cat == a_) & ~seam_r)[0]
        for vi in va:
            loc, nrm, fi, dist = tb.find_nearest(Vector(P[vi]), 0.03)
            if loc is None: continue
            dvec = Vector(P[vi]) - loc
            if dvec.dot(nrm) < GAPC:
                D[vi] += np.array((loc + nrm * GAPC - Vector(P[vi]))[:]) * 0.5; C[vi] += 1
    mv = C > 0
    if not mv.any(): break
    D[mv] /= C[mv][:, None]
    for _ in range(int(E("CSM", 4))):                         # растекание вдавливания по соседней коже
        D2 = D.copy()
        for vi in nring(np.where(np.linalg.norm(D, axis=1) > 1e-6)[0].tolist(), 1):
            if seam[vi]: continue
            nb = list(adj.get(vi, ()))
            if nb: D2[vi] = np.maximum(np.abs(D[vi]), 0) * np.sign(D[vi]) * 0.5 + D[nb].mean(0) * 0.5 if not mv[vi] else D[vi]
        D = D2
    P += D
    print("контакт тел, шаг %d: вдавлено вершин %d, макс. %.1f мм" % (it + 1, int(mv.sum()), np.linalg.norm(D, axis=1).max() * 1e3))
# ---- складки при сгибе: смятая кожа расправляется сглаживанием без потери объёма (Таубин) в полосе складки, до нуля пересечений
PAIRS = ((1, 0), (2, 0), (3, 0), (4, 0), (3, 4), (1, 3), (2, 4))
def find_bad(P_):
    out = []
    tr = {}
    for k in range(5):
        idx = np.where(pc == k)[0]; tr[k] = (BT.FromPolygons([Vector(p) for p in P_], [polys[i] for i in idx]), idx)
    for a_, b_ in PAIRS:
        ov = tr[a_][0].overlap(tr[b_][0]); ia, ib = tr[a_][1], tr[b_][1]
        for i, j in ov:
            fi, fj = ia[i], ib[j]; si = set(polys[fi]); sj = set(polys[fj])
            if si & sj: continue
            r = set(si)
            for vv in si: r |= adj.get(vv, set())
            if r & sj: continue
            out.append((fi, fj))
    return out
nbl = [np.array(sorted(adj.get(i, ())), dtype=int) for i in range(N)]
for rnd in range(int(E("FOLDR", 0))):
    bad = find_bad(P)
    print("складки, круг %d: пересекающихся пар граней %d" % (rnd, len(bad)))
    if not bad: break
    bv = set()
    for fi, fj in bad: bv |= set(polys[fi]) | set(polys[fj])
    band = np.array(sorted(nring(list(bv), int(E("FOLDW", 3)))), dtype=int)
    for _ in range(int(E("FOLDIT", 12))):
        for lam in (0.5, -0.53):
            L = np.array([P[nbl[i]].mean(0) - P[i] if len(nbl[i]) else np.zeros(3) for i in band]); P[band] += lam * L
# ---- вдавливание мягких тканей: вершина части A, ушедшая внутрь части B (луч по нормали выходит из B изнутри), выводится наружу;
#      обе стороны — пополам, смещение растекается по соседней коже (как мягкая ткань при упоре)
PP = [list(p) for p in polys]
def vnormals(P_):
    Nv = np.zeros_like(P_)
    for f in PP:
        n = np.zeros(3); k = len(f)
        for t in range(k):
            a0, b0 = P_[f[t]], P_[f[(t + 1) % k]]; n += np.cross(a0, b0)
        for v in f: Nv[v] += n
    return Nv / (np.linalg.norm(Nv, axis=1)[:, None] + 1e-12)
PAIRS2 = ((1, 0), (0, 1), (2, 0), (0, 2), (3, 0), (0, 3), (4, 0), (0, 4), (3, 4), (4, 3), (1, 3), (3, 1), (2, 4), (4, 2))
far = {}
def inside_list(P_):
    Nv = vnormals(P_); res = []
    tr = {}
    for k in range(5):
        idx = np.where(pc == k)[0]; tr[k] = (BT.FromPolygons([Vector(p) for p in P_], [polys[i] for i in idx]), idx)
    for a_, b_ in PAIRS2:
        tb, ib = tr[b_]
        for vi in np.where(cat == a_)[0]:
            o = Vector(P_[vi]); d = Vector(Nv[vi]); hit = tb.ray_cast(o + d * 1e-5, d, 0.06)
            if hit[0] is None: continue
            fj = ib[hit[2]]
            if vi in far.setdefault(fj, nring(list(polys[fj]), 3)): continue        # соседняя кожа у шва
            if d.dot(hit[1]) > 0.2: res.append((vi, hit[3], fj))
    return res, Nv
for rnd in range(int(E("PENR", 8))):
    ins, Nv = inside_list(P)
    dmax = max([x[1] for x in ins], default=0)
    print("вдавливание, круг %d: вершин внутри другой части %d, глубже всего %.1f мм" % (rnd, len(ins), dmax * 1e3))
    if rnd == 0:
        vin = set(x[0] for x in ins); json_bad0 = [i for i, f in enumerate(polys) if set(f) & vin]
        import json; json.dump(json_bad0, open(a[1] + ".in.json", "w"))
        for k_ in range(5):
            sel = [x for x in ins if cat[x[0]] == k_]
            if sel: print("   часть %d внутри: %d верш., z %.2f–%.2f, глубина до %.0f мм" % (k_, len(sel), min(P[x[0], 2] for x in sel), max(P[x[0], 2] for x in sel), max(x[1] for x in sel) * 1e3))
    if not ins: break
    D = np.zeros_like(P); C = np.zeros(N)
    for vi, dist, fj in ins:
        D[vi] += Nv[vi] * (dist * 0.5 + 0.0008); C[vi] += 1
        for vj in polys[fj]: D[vj] -= Nv[vi] * (dist * 0.5 + 0.0008) / len(polys[fj]); C[vj] += 1
    m_ = C > 0; D[m_] /= C[m_][:, None]
    band = np.array(sorted(nring(np.where(m_)[0].tolist(), int(E("PENW", 4)))), dtype=int); Dm = D.copy()
    for _ in range(int(E("PENS", 6))):                                   # растекание: соседи получают долю, вдавленные сохраняют полное
        L = np.array([Dm[nbl[i]].mean(0) if len(nbl[i]) else np.zeros(3) for i in band])
        Dm[band] = np.where(m_[band][:, None], D[band], L)
    P += Dm
# ---- промежность: гладкая поверхность (складка сгиба разглажена; рельеф не моделируется — правила проекта)
cr = np.clip((E("CRX", 0.055) - np.abs(co[:, 0])) / 0.025, 0, 1) * np.clip((co[:, 2] - 0.78) / 0.04, 0, 1) * np.clip((0.97 - co[:, 2]) / 0.04, 0, 1)
crv = np.where(cr > 0)[0]
for _ in range(int(E("CRIT", 30))):
    L = np.array([P[nbl[i]].mean(0) - P[i] for i in crv]); P[crv] += (0.5 * cr[crv])[:, None] * L
    L = np.array([P[nbl[i]].mean(0) - P[i] for i in crv]); P[crv] -= (0.52 * cr[crv])[:, None] * L
for _ in range(int(E("CRIT2", 10))):
    L = np.array([P[nbl[i]].mean(0) - P[i] for i in crv]); P[crv] += (0.5 * cr[crv])[:, None] * L
print("промежность разглажена: вершин %d" % len(crv))
# ---- перетяжки на переходе весов (кольцо у плеча и т.п.): по тесту рук с телом (как arm_contact) — местное разглаживание до нуля
wa_ = np.zeros(N)
for v in me.vertices:
    for g in v.groups:
        nm_ = bo.vertex_groups[g.group].name
        if nm_.startswith(("DEF-upper_arm", "DEF-forearm", "DEF-hand", "DEF-f_", "DEF-thumb", "DEF-palm")): wa_[v.index] += g.weight
A_ = wa_ > 0.6; iA_ = [k for k, f in enumerate(polys) if all(A_[i] for i in f)]; iB_ = [k for k, f in enumerate(polys) if not any(A_[i] for i in f)]
# ---- упор мягких тканей по найденным парам граней: вершина за плоскостью встречной грани выводится наружу (обе стороны пополам),
#      смещение растекается по соседней коже
def fnorm(P_, f):
    n = np.zeros(3); k = len(f)
    for t in range(k): n += np.cross(P_[f[t]], P_[f[(t + 1) % k]])
    return n / (np.linalg.norm(n) + 1e-12)
def new_pairs(P_):
    out = [(iA_[i], iB_[j]) for i, j in BT.FromPolygons([Vector(p) for p in P_], [polys[i] for i in iA_]).overlap(BT.FromPolygons([Vector(p) for p in P_], [polys[i] for i in iB_]))]
    for fi, fj in find_bad(P_):
        if np.linalg.norm(co[list(polys[fi])].mean(0) - co[list(polys[fj])].mean(0)) > E("RNEAR", 0.03): out.append((fi, fj))
        elif (pc[fi] in (1, 2) or pc[fj] in (1, 2)) and not (nring(list(polys[fi]), int(E("ARMRING", 4))) & set(polys[fj])): out.append((fi, fj))   # рука прижата к боку
    return out
for rnd in range(int(E("PUSHR", 10))):
    pr = new_pairs(P)
    print("упор тканей, круг %d: пар граней %d" % (rnd, len(pr)))
    if not pr: break
    D = np.zeros_like(P); C = np.zeros(N)
    for fi, fj in pr:
        for f1, f2 in ((fi, fj), (fj, fi)):
            n2 = fnorm(P, polys[f2]); c2 = P[list(polys[f2])].mean(0)
            for v in polys[f1]:
                d = np.dot(P[v] - c2, n2)
                if d < GAPC: D[v] += n2 * (GAPC - d) * 0.6; C[v] += 1
    m_ = C > 0; D[m_] /= C[m_][:, None]
    band = np.array(sorted(nring(np.where(m_)[0].tolist(), int(E("PUSHW", 3)))), dtype=int); Dm = D.copy()
    for _ in range(int(E("PUSHS", 4))):
        L = np.array([Dm[nbl[i]].mean(0) if len(nbl[i]) else np.zeros(3) for i in band])
        Dm[band] = np.where(m_[band][:, None], D[band], L)
    P += Dm
for rnd in range(int(E("RLXR", 0))):
    ov_ = BT.FromPolygons([Vector(p) for p in P], [polys[i] for i in iA_]).overlap(BT.FromPolygons([Vector(p) for p in P], [polys[i] for i in iB_]))
    if rnd % 5 == 0 or not ov_: print("перетяжки рук, круг %d: пар граней %d" % (rnd, len(ov_)))
    if not ov_: break
    vv_ = set()
    for i, j in ov_: vv_ |= set(polys[iA_[i]]) | set(polys[iB_[j]])
    band_ = np.array(sorted(nring(list(vv_), 2)))
    for _ in range(3):
        for lam in (0.5, -0.52):
            L = np.array([P[nbl[i]].mean(0) - P[i] for i in band_]); P[band_] += lam * L
# ---- пол: колени/голени — опора; грудь мягко сплющивается о пол (без проникновения)
floor = P[:, 2].min() if E("FLAUTO", 0) else None
zmin_knee = P[np.array([any(bo.vertex_groups[g.group].name.startswith("DEF-shin") for g in v.groups) for v in me.vertices]), 2].min()
P[:, 2] -= zmin_knee; hc[:, 2] -= zmin_knee
pen = np.clip(-P[:, 2], 0, None); soft_reg = np.clip(wbr * 2, 0, 1) + bel
print("до упора: ниже пола вершин %d, глубже всего %.1f мм" % ((pen > 0).sum(), pen.max() * 1e3))
for nm_, msk in (("колени/голени", None),):
    pass
Ppre = P.copy()
softm = (np.clip(wbr * 2, 0, 1) + bel) > 0.05
P[:, 2] = np.where(P[:, 2] < 0, 0.0, P[:, 2])   # упор в пол; у мягких тканей ниже — растекание
# ---- каре: пряди под весом (жёсткость у корня 7g, у кончиков 3,5g — как в игре), упор в кожу и пол
Rh3 = Rbone("DEF-spine.006"); hdown = Rh3 @ down
ang = math.acos(max(-1, min(1, hdown.dot(down))))
hc0 = np.array([v.co[:] for v in hair.data.vertices]); ztop = hc0[:, 2].max(); tl = np.clip((ztop - 0.06 - hc0[:, 2]) / 0.16, 0, 1)
ax = hdown.cross(down)
if ax.length > 1e-6:
    ax.normalize(); Kh3 = Kh.to_3x3()
    piv = np.array((Kh @ Vector((0, 0.01, ztop - 0.06)))[:]); piv[2] -= zmin_knee
    for i in range(len(hc)):
        k = 1 / 7 + (1 / 3.5 - 1 / 7) * tl[i]; th = math.asin(min(1, math.sin(ang) * k)) * tl[i]
        q = Quaternion(ax, th); hc[i] = np.array((q @ Vector(hc[i] - piv))[:]) + piv
print("голова наклонена от отвеса на %.0f°; кончики каре отклоняются к полу до %.0f°" % (math.degrees(ang), math.degrees(math.asin(min(1, math.sin(ang) / 3.5)))))
# упор каре в кожу
from mathutils.bvhtree import BVHTree
pm.vertices.foreach_set("co", P.astype(np.float32).ravel()); pm.update()
bvh = BVHTree.FromPolygons([Vector(p) for p in P], [p.vertices[:] for p in pm.polygons])
npush = 0
for i in range(len(hc)):
    loc, nrm, idx, dist = bvh.find_nearest(Vector(hc[i]))
    if loc is None: continue
    dv = Vector(hc[i]) - loc
    if dv.dot(nrm) < E("GAP", 0.004): hc[i] = np.array((loc + nrm * E("GAP", 0.004))[:]); npush += 1
hc[:, 2] = np.maximum(hc[:, 2], 0.002)
print("каре: вытолкнуто из-под кожи %d вершин" % npush)
# ---- запекание
[bo.modifiers.remove(m_) for m_ in list(bo.modifiers)]; bo.data = pm; pm.name = "body_yoga"
at = (pm.attributes.remove(pm.attributes["ny_rest"]) if "ny_rest" in pm.attributes else None) or pm.attributes.new("ny_rest", 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set("vector", co.astype(np.float32).ravel())
ac = pm.attributes.new("part", 'INT', 'POINT'); ac.data.foreach_set("value", cat.astype(np.int32))
sub = bo.modifiers.new("sub", 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
for p in pm.polygons: p.use_smooth = True
hm = hair.data.copy(); hm.vertices.foreach_set("co", hc.astype(np.float32).ravel()); hm.update(); hair.data = hm
ar.location.z -= zmin_knee; ar.hide_render = True; ar.hide_viewport = True
P2 = P
def reg(nm, msk):
    if msk.sum() == 0: return
    print("  %-14s min z %+6.1f мм" % (nm, Ppre[msk, 2].min() * 1e3))
def gmask(prefs):
    w = soft_w([g.name for g in bo.vertex_groups if g.name.startswith(prefs)]); return w > 0.5
print("касания пола (0 = касание):")
reg("колени/голени", gmask(("DEF-shin",))); reg("стопы", co[:, 2] < 0.16); reg("грудь", wbr > 0.3); reg("живот", bel > 0.5)
reg("лицо/подбородок", co[:, 2] > 1.56); reg("кисти", gmask(("DEF-hand", "DEF-f_", "DEF-thumb", "DEF-palm"))); reg("локти/предпл.", gmask(("DEF-forearm",)))
for sd in "LR": print("  стопа %s: ось %s" % (sd, tuple(round(x, 2) for x in (Myo["DEF-foot." + sd].to_3x3().normalized().col[1]))))
print("высота таза %.3f м; верх тела %.3f" % (P2[glu > 0.5, 2].max(), P2[:, 2].max()))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
# ---- проверка пересечений частей тела — числом
from mathutils.bvhtree import BVHTree as BT
def tree(k):
    idx = np.where(pc == k)[0]; return BT.FromPolygons([Vector(p) for p in P], [polys[i] for i in idx]), idx
trees = {k: tree(k) for k in range(5)}; BAD = []
nmz = {0: "корпус", 1: "рука L", 2: "рука R", 3: "нога L", 4: "нога R"}
for a_, b_ in ((1, 0), (2, 0), (3, 0), (4, 0), (3, 4), (1, 3), (2, 4)):
    ov = trees[a_][0].overlap(trees[b_][0]); ia, ib = trees[a_][1], trees[b_][1]
    ov = [(ia[i], ib[j]) for i, j in ov if not (set(polys[ia[i]]) & set(polys[ib[j]]))]
    # соседство по сетке (кольцо вершин) — не пересечение: швы между частями
    def ring2(f):
        r = set(polys[f])
        for vv in list(r): r |= adj.get(vv, set())
        return r
    ov = [(i, j) for i, j in ov if not (ring2(i) & set(polys[j]))]
    ov = [(i, j) for i, j in ov if np.linalg.norm(co[list(polys[i])].mean(0) - co[list(polys[j])].mean(0)) > E("RNEAR", 0.03) or ((pc[i] in (1, 2) or pc[j] in (1, 2)) and not (nring(list(polys[i]), int(E("ARMRING", 4))) & set(polys[j])))]   # новые контакты позы; рука у бока — всегда
    if os.environ.get("DBGP") and ov:
        for i, j in ov[:4]:
            ci, cj = co[list(polys[i])].mean(0), co[list(polys[j])].mean(0)
            print("     покой: %s ↔ %s (%.0f мм); поза: %s ↔ %s" % (np.round(ci, 3), np.round(cj, 3), np.linalg.norm(ci - cj) * 1e3, np.round(P[list(polys[i])].mean(0), 3), np.round(P[list(polys[j])].mean(0), 3)))
    zs = [P[list(polys[i]), 2].mean() for i, j in ov]; BAD.extend([int(i) for i, j in ov] + [int(j) for i, j in ov])
    print("  пересечение %s × %s: пар граней %d%s" % (nmz[a_], nmz[b_], len(ov), (", высота %.2f–%.2f" % (min(zs), max(zs))) if ov else ""))
import json; json.dump(sorted(set(BAD)), open(a[1] + ".bad.json", "w")); bpy.ops.wm.save_as_mainfile(filepath=a[1])
