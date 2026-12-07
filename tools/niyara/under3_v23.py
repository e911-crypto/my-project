"""Комплект белья по образцу 3 (оливковый бесшовный трикотаж: топ на широких бретелях + трусы с полным покрытием).
Ткань строится по ВЫЧИСЛЕННОЙ (сглаженной subsurf) поверхности тела со сдвигом по нормали — она параллельна коже и не может
её пересечь; кромки — разрез по аналитическим кривым F(P) = 0 с дотяжкой граничных вершин до кривой.
python under3.py -- posed.blend out.blend      (тело уже в позе; LEV — уровень подразделения, по умолчанию 3)"""
import bpy, bmesh, sys, os, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
import scipy.sparse as sp
from scipy.sparse.csgraph import dijkstra
import scipy.ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
E = lambda k, d: float(os.environ.get(k, d))
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
for nm in ("top", "jacket", "jeans", "boots", "leggings", "sneakers"):
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
o = bpy.data.objects["cm_reom"]; me = o.data
for md in list(o.modifiers):
    if md.type == 'MASK': o.modifiers.remove(md)
if o.vertex_groups.get("show"): o.vertex_groups.remove(o.vertex_groups["show"])
co = np.array([v.co[:] for v in me.vertices]); n = len(co); J = RL.joints(co); W = RL.weights()
def wsum(keys):
    w = np.zeros(n)
    for nm, (idx, ww) in W.items():
        if nm.startswith(tuple("DEF-" + k for k in keys)): w[idx] += ww
    return w
tot = wsum(("",)); w_leg = wsum(("thigh", "shin")) / np.maximum(tot, 1e-9); w_arm = wsum(("upper_arm", "forearm", "hand", "palm", "f_", "thumb")) / np.maximum(tot, 1e-9)
for nm, w in (("u3_wa", w_arm), ("u3_wl", w_leg)):          # веса переносятся на плотную сетку самим подразделением (по топологии, а не по близости)
    at = me.attributes.get(nm) or me.attributes.new(nm, 'FLOAT', 'POINT'); at.data.foreach_set("value", w.astype(np.float32))
sb = o.modifiers["sub"]; LEV = int(E("LEV", 3)); sb.levels = LEV; sb.render_levels = LEV
dg = bpy.context.evaluated_depsgraph_get(); em = o.evaluated_get(dg).to_mesh(); nv = len(em.vertices)
V = np.empty(nv * 3, np.float32); em.vertices.foreach_get("co", V); V = V.reshape(-1, 3).astype(float)
Nn = np.empty(nv * 3, np.float32); em.vertex_normals.foreach_get("vector", Nn); Nn = Nn.reshape(-1, 3).astype(float)
pv = np.empty(len(em.polygons) * 4, np.int32); em.polygons.foreach_get("vertices", pv); pv = pv.reshape(-1, 4)
pm = np.empty(len(em.polygons), np.int32); em.polygons.foreach_get("material_index", pm)
def eattr(nm):
    x = np.empty(nv, np.float32); em.attributes[nm].data.foreach_get("value", x); return x.astype(float)
wa = eattr("u3_wa"); wl = eattr("u3_wl")
vm = np.zeros(nv, int) - 1
for k in range(4): np.maximum.at(vm, pv[:, k], pm)
z_nb = float(J["spine.003_tail"][2]); vmn = np.full(nv, 99)
for k in range(4): np.minimum.at(vmn, pv[:, k], pm)
skin = ((vm >= 4) & (vm <= 6)) | ((vm == 3) & (vmn == 3) & (V[:, 2] < z_nb + 0.02) & (V[:, 2] > z_nb - 0.08)); ax = np.abs(V[:, 0])
print("кожа головы/шеи ниже основания шеи (верх плеч): %d вершин добавлено в область одежды" % int(((vm == 3) & skin).sum()))
print("тело: уровень %d, вершин %d; веса перенесены (w_arm %.2f..%.2f)" % (LEV, nv, wa.min(), wa.max()))
# ---------------- уровни тела
c_ = skin & (ax < 0.02) & (V[:, 2] < J["thigh.L_head"][2]) & (V[:, 2] > J["thigh.L_head"][2] - 0.25) & (wl < 0.55); zc = float(V[c_][:, 2].min())
z_nb = float(J["spine.003_tail"][2]); t_ = (vm == 4) & (wa < 0.2) & (V[:, 2] > zc + 0.22) & (V[:, 2] < z_nb - 0.04); zb2 = float(V[t_][np.argmin(V[t_][:, 1]), 2]); x_ap = float(ax[t_][np.argmin(V[t_][:, 1])])
STRAP = E("STRAP", 0.034); x_out = float(J["upper_arm.L_head"][0]) - E("XOUT", 0.023); x_in = x_out - STRAP; xc_ = (x_out + x_in) / 2
s_ = skin & (np.abs(ax - xc_) < 0.004) & (V[:, 2] > z_nb - 0.08); k_ = np.argmax(V[s_][:, 2]); z_sh = float(V[s_][k_, 2]); y_sh = float(V[s_][k_, 1]); L = z_sh - zc
bl_ = skin & (wa > 0.35) & (wa < 0.65) & (V[:, 2] > zb2 - 0.05) & (V[:, 2] < z_sh); k_ = np.argmin(V[bl_][:, 2]); z_pit = float(V[bl_][k_, 2]); y_pit = float(V[bl_][k_, 1])
k6184 = co[6184]; z_nav = float(k6184[2])                     # пупок (вершина исходной сетки, см. navel.py)
z_hem = z_sh - E("FHEM", 0.485) * L; z_scb = z_sh - E("FSCB", 0.29) * L; z_scf = zb2 + E("SCF", 0.055)
z_bt = min(z_sh - E("FBT", 0.594) * L, z_nav - E("NAVGAP", 0.040)); z_side = z_bt - E("SIDE", 0.35) * (z_bt - zc); zc_e = zc - 0.003
h_ = skin & (wa < 0.3) & (np.abs(V[:, 2] - z_side) < 0.006); xs = float(ax[h_].max()); y_hs = float(V[h_][ax[h_] > 0.97 * xs][:, 1].mean())
z_ap = z_pit - E("APDROP", 0.022)
print("уровни: плечо %.3f, пах %.3f, L = %.3f; линия груди %.3f (вершина |x| = %.3f), подмышка %.3f (y %.3f), пупок %.3f" % (z_sh, zc, L, zb2, x_ap, z_pit, y_pit, z_nav))
print("крой (доли L от плеча): низ выреза спины %.3f, спереди %.3f, низ топа %.3f, верх трусов %.3f (на %.0f мм ниже пупка), бок выреза ноги %.3f; полуширина бёдер %.3f" % ((z_sh - z_scb) / L, (z_sh - z_scf) / L, (z_sh - z_hem) / L, (z_sh - z_bt) / L, (z_nav - z_bt) * 1e3, (z_sh - z_side) / L, xs))
if os.environ.get("DBG"):
    print("ширина по дельтам: макс |x| кожи на высоте плечевого сустава-0.05: %.3f" % ax[skin & (np.abs(V[:, 2] - (J["upper_arm.L_head"][2] - 0.05)) < 0.01)].max())
    yb_ = lambda zz: np.interp(zz, [z_side, z_pit, z_sh], [y_hs, y_pit, y_sh])
    for zz in np.arange(z_pit - 0.03, z_sh + 0.011, 0.015):
        s0 = skin & (np.abs(V[:, 2] - zz) < 0.005); bkq = V[:, 1] > yb_(zz); r = []
        for thr in (0.3, 0.5, 0.7):
            for sd_ in (True, False):
                q = s0 & (wa < thr) & (bkq == sd_); r.append(ax[q].max() if q.sum() else float("nan"))
        print("   z=%.3f: макс |x| при w_arm<0.3 сзади %.3f / спереди %.3f; <0.5: %.3f / %.3f; <0.7: %.3f / %.3f" % ((zz,) + tuple(r)))
sig = lambda x: 1 / (1 + np.exp(-np.clip(x, -40, 40)))
smz = lambda x, a_, b_: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a_) / (b_ - a_), 0, 1))
y_mid = float(J["upper_arm.L_head"][1]) - 0.030
def back(P): return sig((P[:, 1] - np.interp(P[:, 2], [z_side, z_pit, z_sh], [y_hs, y_mid, y_sh])) / 0.02)      # 0 — спереди, 1 — сзади (плавно)
def rbox(d1, d2, r):                                          # проём {d1 > 0} ∩ {d2 > 0} со скруглённым углом радиуса r: > 0 внутри проёма
    q1, q2 = r - d1, r - d2; return r - (np.hypot(np.maximum(q1, 0), np.maximum(q2, 0)) + np.minimum(np.maximum(q1, q2), 0))
R_SC, R_AH = E("RSC", 0.034), E("RAH", 0.028); P_F, P_B = E("PF", 1.15), E("PB", 1.4); U0 = E("GUS", 0.025) / xs
from scipy.interpolate import PchipInterpolator
# наружный край бретели/проймы идёт по складке «рука–туловище» (замерена по профилям этой фигуры: сзади складка 0.13 у подмышки, спереди 0.145–0.175), у плеча — x_out
_zb = [z_pit - 0.08, z_pit - 0.02, z_pit, z_pit + 0.025, z_pit + 0.045, z_pit + 0.075, z_pit + 0.11, z_sh, z_sh + 0.08]; _xb = [x_out - 0.040, x_out - 0.036, x_out - 0.033, x_out - 0.030, x_out - 0.022, x_out - 0.012, x_out - 0.004, x_out, x_out]
_zf = [z_pit - 0.08, z_pit - 0.02, z_pit + 0.005, z_pit + 0.025, z_pit + 0.045, z_pit + 0.065, z_pit + 0.085, z_pit + 0.105, z_pit + 0.135, z_sh, z_sh + 0.08]; _xf = [x_out + 0.010, x_out + 0.008, x_out + 0.003, x_out - 0.004, x_out - 0.011, x_out - 0.016, x_out - 0.019, x_out - 0.016, x_out - 0.007, x_out, x_out]
XOB, XOF = PchipInterpolator(_zb, _xb), PchipInterpolator(_zf, _xf)
def x_arm_of(z, b): zz = np.clip(z, _zb[0], _zb[-1]); return XOF(zz) * (1 - b) + XOB(zz) * b
def F_top(P, w=None):
    x_ = np.abs(P[:, 0]); z = P[:, 2]; b = back(P)
    x_arm = x_arm_of(z, b); x_i = x_arm - STRAP
    z_sc = z_scf * (1 - b) + z_scb * b + 0.008 * np.minimum(x_ / x_in, 1.0) ** 2
    Fsc = -rbox(x_i - x_, z - z_sc, R_SC)
    Fah = -rbox(x_ - x_arm, z - z_ap, R_AH)
    if isinstance(w, str): return Fsc, Fah
    F = np.minimum(np.minimum(z - z_hem, Fsc), Fah)
    return F
def F_leg(P, w=None):
    x_ = np.abs(P[:, 0]); z = P[:, 2]; b = back(P); g = np.clip((x_ / xs - U0) / (1 - U0), 0, 1.3); p = P_F * (1 - b) + P_B * b
    return np.minimum(z_bt - z, z - (zc_e + (z_side - zc_e) * g ** p))
# ---------------- препятствие (тело) для проверок и натяжения
reg = skin & (V[:, 2] > zc - 0.06) & (V[:, 2] < z_sh + 0.06); ri = np.nonzero(reg)[0]; VB, NB = V[ri], Nn[ri]; kdB = cKDTree(VB)
fr_ = reg[pv].all(1); tri_ = np.concatenate([pv[fr_][:, [0, 1, 2]], pv[fr_][:, [0, 2, 3]]]); bvh = BVHTree.FromPolygons(V.tolist(), tri_.tolist())
def sd_body(P):
    d, j = kdB.query(P); return ((P - VB[j]) * NB[j]).sum(1), j
ft_ = fr_ & (wa[pv] < 0.5).all(1); trt_ = np.concatenate([pv[ft_][:, [0, 1, 2]], pv[ft_][:, [0, 2, 3]]]); bvh_t = BVHTree.FromPolygons(V.tolist(), trt_.tolist())      # туловище и ноги без рук
def occluded(P, N, D=0.04):
    """Точка внутри складки: луч по нормали упирается в тело ближе D (стенки межъягодичной складки, складка под грудью)."""
    out = np.zeros(len(P), bool)
    for i in range(len(P)):
        out[i] = bvh_t.ray_cast(Vector(P[i] + N[i] * 0.0015), Vector(N[i]), D)[0] is not None
    return out
_ei = np.nonzero(reg & (wa < 0.5) & (V[:, 2] > zc - 0.02) & (V[:, 2] < z_sh + 0.03))[0]
def make_env(D):
    oc = occluded(V[_ei], Nn[_ei], D); print("наружная оболочка тела (D = %.0f мм): %d точек, в складках %d" % (D * 1e3, int((~oc).sum()), int(oc.sum()))); return (cKDTree(V[_ei][~oc]), V[_ei][~oc], Nn[_ei][~oc])
ENV = make_env(0.04); VE = ENV[1]
def sd_env(P, env=None):
    kd, VE_, NE_ = env or ENV; d, j = kd.query(P); sd = ((P - VE_[j]) * NE_[j]).sum(1); return np.where(d < 0.008, sd, 1.0), NE_[j]      # далёкие точки оболочки (через складку) не учитываются
def onbody(P):
    out = P.copy()
    for i in range(len(P)):
        r = bvh.find_nearest(Vector(P[i]))
        if r[0] is not None: out[i] = r[0]
    return out
def grad(Ff, P, h=3e-4):
    g = np.zeros_like(P)
    for k in range(3):
        d = np.zeros(3); d[k] = h; g[:, k] = (Ff(P + d) - Ff(P - d)) / (2 * h)
    return g
def cut(name, Ff, dom):
    """Вырезает вещь из плотной сетки тела по F > 0. Возвращает bmesh (вершины лежат на теле) и номера граничных вершин."""
    Fv = Ff(V, wa); fsel = dom[pv].all(1) & (Fv[pv].max(1) > 0); faces = pv[fsel]; used = np.unique(faces); bm = bmesh.new(); lay = bm.verts.layers.float.new("f"); vmap = {}
    for i in used:
        v = bm.verts.new(V[i]); f = float(Fv[i]); v[lay] = f if abs(f) > 1e-7 else 1e-7; vmap[int(i)] = v
    for f in faces:
        try: bm.faces.new([vmap[int(i)] for i in f])
        except ValueError: pass
    bm.verts.ensure_lookup_table(); bm.verts.index_update(); snap = {}
    for e in bm.edges:                                       # вершина рядом с кромкой сдвигается на кромку (без узких клиньев)
        a_, b_ = e.verts; fa, fb = a_[lay], b_[lay]
        if fa * fb < 0:
            t = fa / (fa - fb); pos = a_.co.lerp(b_.co, t); v, dist = (a_, t) if t < 0.3 else ((b_, 1 - t) if t > 0.7 else (None, 0))
            if v is not None and (v.index not in snap or dist * e.calc_length() < snap[v.index][1]): snap[v.index] = (pos.copy(), dist * e.calc_length())
    for i, (pos, _) in snap.items(): bm.verts[i].co = pos; bm.verts[i][lay] = 0.0
    for e in list(bm.edges):
        a_, b_ = e.verts; fa, fb = a_[lay], b_[lay]
        if fa * fb < 0:
            t = fa / (fa - fb); pos = a_.co.lerp(b_.co, t); ne, nvx = bmesh.utils.edge_split(e, a_, t); nvx.co = pos; nvx[lay] = 0.0
    mixed = 0
    for f in list(bm.faces):
        vs = list(f.verts); sg = [1 if v[lay] > 0 else (-1 if v[lay] < 0 else 0) for v in vs]
        if 1 not in sg or -1 not in sg: continue
        m = len(vs); st = [k for k in range(m) if sg[k] == 1 and sg[k - 1] != 1]
        if len(st) != 1: mixed += 1; continue
        k0 = st[0]; k1 = k0
        while sg[(k1 + 1) % m] == 1: k1 = (k1 + 1) % m
        za, zb = vs[k0 - 1], vs[(k1 + 1) % m]
        if za[lay] != 0.0 or zb[lay] != 0.0 or za is zb: mixed += 1; continue
        try: bmesh.utils.face_split(f, za, zb)
        except Exception: mixed += 1
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if min(v[lay] for v in f.verts) < 0 or max(v[lay] for v in f.verts) <= 0], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.verts.ensure_lookup_table(); bm.verts.index_update(); bm.edges.ensure_lookup_table()
    # самая большая связная часть (отбрасываются случайные островки)
    seen = np.zeros(len(bm.verts), int) - 1; comp = 0
    for v0 in bm.verts:
        if seen[v0.index] >= 0: continue
        st = [v0]; seen[v0.index] = comp
        while st:
            v = st.pop()
            for e in v.link_edges:
                u = e.other_vert(v)
                if seen[u.index] < 0: seen[u.index] = comp; st.append(u)
        comp += 1
    if comp > 1:
        big = np.argmax(np.bincount(seen))
        if os.environ.get("DBG"):
            for c in range(comp):
                if c != big: q = np.array([v.co[:] for v in bm.verts if seen[v.index] == c]); print("   островок: вершин %d, x %.3f..%.3f, y %.3f..%.3f, z %.3f..%.3f" % (len(q), q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max(), q[:, 2].min(), q[:, 2].max()))
        pass; bmesh.ops.delete(bm, geom=[v for v in bm.verts if seen[v.index] != big], context='VERTS'); bm.verts.ensure_lookup_table(); bm.verts.index_update()
    print("%s: вершин %d, граней %d, неразрезанных граней на кромке %d, отброшено островков %d" % (name, len(bm.verts), len(bm.faces), mixed, comp - 1))
    return bm
def arrays(bm):
    bm.verts.ensure_lookup_table(); bm.verts.index_update(); P = np.array([v.co[:] for v in bm.verts]); ed = np.array([[e.verts[0].index, e.verts[1].index] for e in bm.edges])
    bnd = np.array([v.is_boundary for v in bm.verts]); bnb = {v.index: [e.other_vert(v).index for e in v.link_edges if e.is_boundary] for v in bm.verts if v.is_boundary}
    m = len(P); A = sp.coo_matrix((np.ones(len(ed) * 2), (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), shape=(m, m)).tocsr(); deg = np.asarray(A.sum(1)).ravel(); M = sp.diags(1 / np.maximum(deg, 1)) @ A
    return P, ed, bnd, bnb, M
def refine_edge(P, bnd, bnb, M, Ff):
    """Граничные вершины — точно на кривой F = 0 (по поверхности тела) и равномерно вдоль кромки; соседние ряды расправляются."""
    bi = np.nonzero(bnd)[0]; an = np.abs(Ff(P[bi])) < 0.004; bi = bi[an]            # кромки, заданные весами (на руке), не трогаются
    def newton(k=3):
        for _ in range(k):
            Q = P[bi]; f = Ff(Q); g = grad(Ff, Q); _, j = sd_body(Q); nb_ = NB[j]; g -= (g * nb_).sum(1)[:, None] * nb_; g2 = np.maximum((g * g).sum(1), 1e-6)
            st = -(f / g2)[:, None] * g; ln = np.linalg.norm(st, axis=1); st *= np.minimum(1.0, 0.003 / np.maximum(ln, 1e-9))[:, None]; P[bi] = onbody(Q + st)
    newton(4)
    two = np.array([i for i in bi if len(bnb[i]) == 2]); nbA = np.array([bnb[i][0] for i in two]); nbB = np.array([bnb[i][1] for i in two])
    for _ in range(6):
        P[two] = 0.5 * P[two] + 0.25 * (P[nbA] + P[nbB]); P[bi] = onbody(P[bi]); newton(2)
    ring = np.zeros(len(P), bool); ring[bi] = True; r1 = (M @ ring.astype(float) > 0) & ~bnd; r2 = (M @ (ring | r1).astype(float) > 0) & ~bnd; near = np.nonzero(r2)[0]
    for _ in range(4):
        P[near] = 0.5 * P[near] + 0.5 * (M @ P)[near]; P[near] = onbody(P[near])
    newton(8); f = Ff(P[bi]); g = grad(Ff, P[bi]); dev = np.abs(f) / np.maximum(np.linalg.norm(g, axis=1), 1e-6)
    return float(dev.max()), len(bi), int(bnd.sum())
def geo_dist(P, ed, src):
    m = len(P); w = np.linalg.norm(P[ed[:, 0]] - P[ed[:, 1]], axis=1); G = sp.coo_matrix((np.r_[w, w], (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), shape=(m, m)).tocsr()
    return dijkstra(G, directed=False, indices=np.nonzero(src)[0], min_only=True)
def fill(P0, N, M, fw, iters, rate=0.5):
    """Натяжение по нормали: ткань приподнимается только там, где поверхность вогнута (узкие впадины перекрываются)."""
    h = np.zeros(len(P0))
    for _ in range(iters):
        P = P0 + N * h[:, None]; s = (((M @ P) - P) * N).sum(1); h = np.maximum(h + rate * fw * s, 0.0)
    return h
def bridge(P, M, wb, off, iters, occ=None, free=0, env=None):
    """Мембрана: ткань в зоне стягивается (как эластичная) и ложится «мостом» на выпуклости; препятствие — наружная оболочка тела.
    Вершины, лежавшие внутри складки (occ), сначала свободно вытягиваются на мост между краями складки."""
    P = P.copy(); act = np.nonzero(wb > 0)[0]
    if occ is not None and free:
        fa = np.nonzero(occ & (wb > 0.05))[0]
        for _ in range(free): P[fa] = 0.1 * P[fa] + 0.9 * (M @ P)[fa]
    for it in range(iters):
        P[act] += wb[act, None] * ((M @ P)[act] - P[act])
        if it % 2 == 1 or it == iters - 1:
            sd, nn = sd_env(P[act], env); P[act] += np.maximum(off[act] - sd, 0.0)[:, None] * nn
    return P
def obstacle(P, off, idx, k=3, env=None):
    for _ in range(k):
        sd, nn = sd_env(P[idx], env); P[idx] += np.maximum(off[idx] - sd, 0.0)[:, None] * nn
    return P
def hf_fit(P, N0, M, zone, off, R, iters, alpha=0.0, free=300, g=0.0025, hid_mask=None, gap_max=0.03, body_obst=False):
    """Ткань ложится на «закрытую» карту глубины: взгляд спереди под углом alpha снизу (0 — прямо спереди, 90° — снизу); по телу
    катится шар радиуса R — узкие складки перекрыты плавной дугой, формы сохраняются. Вершины, не видимые с этой стороны,
    вытягиваются на мост между краями складки; тело остаётся препятствием."""
    al = np.radians(alpha); w_ = np.array([0.0, np.cos(al), np.sin(al)]); ev = np.array([0.0, -np.sin(al), np.cos(al)]); zi = zone > 0
    U = P[:, 0]; Vv = P @ ev; x0, x1, z0, z1 = U[zi].min() - 0.04, U[zi].max() + 0.04, Vv[zi].min() - 0.04, Vv[zi].max() + 0.04
    xs = np.arange(x0, x1 + g / 2, g); zs = np.arange(z0, z1 + g / 2, g); h = np.full((len(xs), len(zs)), -3.0); dv = Vector(w_)
    for i, x in enumerate(xs):
        for k, vv in enumerate(zs):
            r = bvh_t.ray_cast(Vector(np.array([x, 0.0, 0.0]) + vv * ev - 2.0 * w_), dv)
            if r[0] is not None: h[i, k] = -float(np.array(r[0]) @ w_)
    r_ = int(round(R / g)); yy, xx = np.mgrid[-r_:r_ + 1, -r_:r_ + 1]; d2 = (xx ** 2 + yy ** 2) * g * g; fp = d2 <= R * R; b = np.where(fp, np.sqrt(np.maximum(R * R - d2, 0)) - R, 0.0)
    hc = ndi.grey_erosion(ndi.grey_dilation(h, footprint=fp, structure=b), footprint=fp, structure=b)
    samp = lambda A, Pq: ndi.map_coordinates(A, [(Pq[:, 0] - x0) / g, (Pq @ ev - z0) / g], order=1, mode="nearest")
    hid = np.zeros(len(P), bool); Pin = P.copy()
    if hid_mask is not None:
        for i in np.nonzero((zone > 0.5) & hid_mask)[0]:          # не видна с этой стороны: луч к наблюдателю упирается в тело
            r = bvh_t.ray_cast(Vector(P[i] + N0[i] * 0.002 - w_ * 0.001), Vector(-w_), 0.2); hid[i] = r[0] is not None and r[3] > 0.003
    face = np.maximum(smz(-(N0 @ w_), 0.25, 0.55), hid.astype(float)); w = zone * face; act = np.nonzero(w > 0)[0]; fa = np.nonzero(hid)[0]; P = P.copy(); wc = np.clip(2 * w[act], 0, 1)
    near = hid.astype(float)
    for _ in range(10): near = np.maximum(near, M @ near)
    wm = w * np.clip(near * 3, 0, 1); am = np.nonzero(wm > 0)[0]
    for _ in range(free if len(fa) else 0): P[fa] = 0.1 * P[fa] + 0.9 * (M @ P)[fa]
    for it in range(iters):
        if it and len(am): P[am] += wm[am, None] * ((M @ P)[am] - P[am])
        tq = P[act] @ w_; mv = np.minimum(tq, -(samp(hc, P[act]) + 1.3 * off[act])) - tq; P[act] += (wc * np.where(~hid[act] & (mv > -gap_max), mv, 0.0))[:, None] * w_
        if len(am) and it % 2 == 1:
            if body_obst: d_, j_ = kdB.query(P[am]); sd = np.where(d_ < 0.008, ((P[am] - VB[j_]) * NB[j_]).sum(1), 1.0); nn = NB[j_]      # в складке препятствие — всё тело (и нижняя сторона груди)
            else: sd, nn = sd_env(P[am])
            P[am] += np.maximum(off[am] - sd, 0.0)[:, None] * nn
        elif not len(am) and it >= 3: break
    return P, hid, float(-((P - Pin) @ w_).min())
def valley(P, M, zone, Dfun, sgn, x_lim=0.14):
    """Широкая впадина между двумя выпуклыми формами (ягодицы; чашки): ткань повторяет форму у вершин, а дно впадины
    сглажено — глубина ткани d_f = D·tanh(d_тела / D), D(z) — предельная глубина. sgn = +1: вид сзади (вершины по +Y), −1: спереди."""
    Bq = VE[(np.abs(VE[:, 0]) < x_lim) & ((VE[:, 1] > y_hs) if sgn > 0 else (VE[:, 1] < y_hs))]; zg = np.arange(P[:, 2].min() - 0.01, P[:, 2].max() + 0.011, 0.005)
    ya = np.array([(sgn * Bq[np.abs(Bq[:, 2] - zz) < 0.005][:, 1]).max() if (np.abs(Bq[:, 2] - zz) < 0.005).any() else np.nan for zz in zg]); ok = ~np.isnan(ya); ya = np.interp(zg, zg[ok], ya[ok])
    ya = np.convolve(np.pad(ya, 2, mode="edge"), np.array([1, 2, 3, 2, 1]) / 9.0, mode="valid"); d_b = np.maximum(np.interp(P[:, 2], zg, ya) - sgn * P[:, 1], 0.0); D = Dfun(P[:, 2]) if callable(Dfun) else Dfun
    if isinstance(D, tuple): s_, d0_, cr_ = D; d_f = np.minimum(d0_ * np.tanh(d_b / d0_) * (1 - s_) + s_ * d_b + cr_, d_b)
    else: d_f = D * np.tanh(d_b / D)
    lift = (d_b - d_f) * zone
    for _ in range(6): lift = 0.5 * lift + 0.5 * (M @ lift)
    lift *= np.clip(zone * 4, 0, 1); Q = P.copy(); Q[:, 1] += sgn * lift; return Q, lambda zq: np.interp(zq, zg, ya)
def precheck(nm, Pg):
    sd = np.array([(lambda r: (Vector(q) - r[0]).dot(r[1]) if r[0] is not None else 1.0)(bfull.find_nearest(Vector(q), 0.02)) for q in Pg]); print("до доводки %s: мин. расстояние ткань–кожа %.2f мм; вершин ткани ближе 0,3 мм к коже или под ней: %d" % (nm, sd.min() * 1e3, int((sd < 0.0003).sum())))
def safety(ob, lift_max=0.003):
    """Точная доводка: ткань нигде не ближе 0,3 мм к коже и кожа не проступает сквозь грани ткани."""
    mg = ob.data; Pg = np.array([v.co[:] for v in mg.vertices]); nfix = 0
    for i in range(len(Pg)):
        r = bfull.find_nearest(Vector(Pg[i]), lift_max)
        if r[0] is None: continue
        sd = (Vector(Pg[i]) - r[0]).dot(r[1])
        if sd < 0.0003 and r[3] < lift_max: Pg[i] = np.array(r[0]) + np.array(r[1]) * 0.00035; nfix += 1
    kdg = cKDTree(Pg); d, _ = kdg.query(V[near_body]); cand = near_body[d < 0.012]; mg.calc_loop_triangles(); tris = [tr.vertices[:] for tr in mg.loop_triangles]; npk = 0; total = np.zeros(len(Pg))
    for rnd in range(6):
        bg = BVHTree.FromPolygons(Pg.tolist(), tris); push = np.zeros(len(Pg)); dirv = np.zeros((len(Pg), 3)); cnt = 0
        for i in cand:
            p = V[i]; r = bg.find_nearest(Vector(p), 0.006)
            if r[0] is None: continue
            dv = np.array(r[0]) - p; sd = float(dv @ Nn[i]); tang = np.linalg.norm(dv - sd * Nn[i])
            if sd < 0.00015 and sd > -0.003 and tang <= 0.0008 + 0.15 * abs(sd) and float(np.array(r[1]) @ Nn[i]) > 0.3:
                cnt += 1; need = 0.0003 - sd
                for k in tris[r[2]]:
                    if need > push[k]: push[k] = need; dirv[k] = Nn[i]
        npk += cnt
        if cnt == 0: break
        push = np.minimum(push, np.maximum(0.002 - total, 0.0)); total += push; Pg += dirv * push[:, None]
    for v, c in zip(mg.vertices, Pg): v.co = c
    mg.update(); return nfix, npk, Pg
OFF, OFF_E = E("OFF", 0.0010), E("OFFE", 0.0005); DBG = bool(os.environ.get("DBG"))
def fabric(name, col):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; lin = lambda c: tuple((x / 255) ** 2.2 for x in c) + (1,)
    b.inputs["Base Color"].default_value = lin(col); b.inputs["Roughness"].default_value = E("ROUGH", 0.62)
    for k, v in (("Sheen Weight", E("SHEEN", 0.15)), ("Sheen Roughness", 0.5), ("Specular IOR Level", 0.3)):
        try: b.inputs[k].default_value = v
        except Exception: pass
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2200.0; nz.inputs["Detail"].default_value = 1.0; nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])      # зерно трикотажа ~0,5 мм
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.10; bp.inputs["Distance"].default_value = 0.0002; nt.links.new(nz.outputs[0], bp.inputs["Height"])
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "hemd"; mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.0095; mr.inputs[2].default_value = 0.0110; nt.links.new(at.outputs["Fac"], mr.inputs[0])
    bp2 = nt.nodes.new("ShaderNodeBump"); bp2.inputs["Strength"].default_value = 0.6; bp2.inputs["Distance"].default_value = 0.00025; nt.links.new(mr.outputs[0], bp2.inputs["Height"]); nt.links.new(bp.outputs[0], bp2.inputs["Normal"])      # двойная кромка по низу топа (тот же цвет)
    nt.links.new(bp2.outputs[0], b.inputs["Normal"])
    return m
COL = tuple(json.loads(os.environ.get("COL", "[56, 62, 38]")))
def finish(name, bm, P, mat, hemd):
    for v, c in zip(bm.verts, P): v.co = c
    for f in bm.faces: f.smooth = True
    m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free(); ob = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(ob); m.materials.append(mat)
    at = m.attributes.new("hemd", 'FLOAT', 'POINT'); at.data.foreach_set("value", hemd.astype(np.float32))
    sd = ob.modifiers.new("solid", "SOLIDIFY"); sd.thickness = E("THICK", 0.0006); sd.offset = 1.0; sd.use_even_offset = True
    return ob
res = {}
# ======================= ТОП
dom_top = skin & (V[:, 2] > z_hem - 0.03) & (V[:, 2] < z_sh + 0.04) & (wa < E("WAMAX", 0.9)) & (vm != 6)
bm = cut("топ", F_top, dom_top); P, ed, bnd, bnb, M = arrays(bm); dev, nb_an, nb_all = refine_edge(P, bnd, bnb, M, F_top); res["top_dev"] = dev
print("топ: кромка — %d граничных вершин (из них по кривым %d), макс. отклонение от кривой %.3f мм" % (nb_all, nb_an, dev * 1e3))
_, j = sd_body(P); N0 = NB[j].copy(); de = geo_dist(P, ed, bnd); bk = back(P); z = P[:, 2]; x_ = np.abs(P[:, 0])
bust = (1 - bk) * smz(z, zb2 - 0.085, zb2 - 0.045) * (1 - smz(z, zb2 + 0.035, zb2 + 0.075)) * smz(de, 0.006, 0.03)       # зона чашек: ткань плотнее, отступ больше, гладкая
off = OFF_E + (OFF - OFF_E) * smz(de, 0.0, 0.010) + E("CUP", 0.0030) * bust
P0 = P + N0 * off[:, None]
wz = (1 - bk) * smz(z, zb2 - E("UB0", 0.125), zb2 - E("UB1", 0.095)) * (1 - smz(z, zb2 + 0.04, zb2 + 0.08)) * smz(de, 0.004, 0.02)      # зона груди
wsp = bk * (1 - smz(x_, 0.03, 0.06)) * smz(de, 0.012, 0.045)                                      # спина: ложбинка позвоночника
fw = smz(de, 0.006, 0.035) * (1 - np.clip(wz * 3, 0, 1)); h = fill(P0, N0, M, fw, int(E("TOPFILL", 60))); P1 = P0 + N0 * h[:, None]
# грудь: ткань прилегает, складка под грудью перекрыта плавной дугой (ткань в складку не уходит)
P2, occ, gap_ = hf_fit(P1, N0, M, wz * (1 - smz(z, zb2 - 0.025, zb2)), off, E("UBR", 0.012), int(E("TOPBR", 150)), E("UBA", 60.0), int(E("TOPFREE", 400)), hid_mask=(bk < 0.05) & (x_ < x_ap + 0.05) & (P1[:, 1] < -0.04) & (z < zb2 - 0.02), body_obst=True)
print("топ: складка под грудью — не видимых (взгляд спереди-снизу) вершин %d, вытянуты на мост; наибольший сдвиг ткани от тела %.0f мм" % (int(occ.sum()), gap_ * 1e3))
# ложбинка между чашками: ткань перекрывает её, оставляя неглубокую впадину
_zc = [zb2 - 0.20, zb2 - 0.10, zb2 - 0.05, zb2 - 0.02, zb2 + 0.03, zb2 + 0.06, zb2 + 0.10, zb2 + 0.25]; _dc = [0.08, 0.06, 0.022, E("TOPSAG", 0.012), E("TOPSAG", 0.012), 0.025, 0.06, 0.08]; DcF = PchipInterpolator(_zc, _dc)
zc_ = (1 - bk) * (1 - smz(x_, x_ap * 0.85, x_ap * 1.08)) * smz(z, zb2 - 0.11, zb2 - 0.07) * (1 - smz(z, zb2 + 0.05, zb2 + 0.09))
P2, _ = valley(P2, M, zc_, DcF(np.clip(z, _zc[0], _zc[-1])), -1.0)
P2, _ = valley(P2, M, bk * (1 - smz(x_, 0.035, 0.06)), np.full(len(P2), E("SPD", 0.003)), 1.0, x_lim=0.06)
# гладкие чашки (под тканью не читаются мелкие детали): сглаживание Таубина, ткань не ближе отступа к коже
cup = np.nonzero(bust > 0.02)[0]; wc = bust[cup][:, None]
_apx = (np.hypot(x_ - x_ap, z - zb2) < 0.03) & (bk < 0.5)
def bump(Pq): return float(np.abs(((Pq - M @ Pq) * N0).sum(1)[_apx]).max())
b0 = bump(P2)
for _ in range(int(E("TAUB", 25))):
    P2[cup] += 0.5 * wc * ((M @ P2)[cup] - P2[cup]); P2[cup] -= 0.52 * wc * ((M @ P2)[cup] - P2[cup])
offc = np.where(bust > 0.02, np.maximum(OFF, off - 0.002), off); P2 = obstacle(P2, offc, cup, 3)
P2 = bridge(P2, M, 0.6 * wz * smz(de, 0.006, 0.03), offc, int(E("BSM", 24))); b1 = bump(P2)
ctr = (x_ < 0.006) & (bk < 0.5) & (np.abs(z - zb2) < 0.006); apx = (np.abs(x_ - x_ap) < 0.012) & (bk < 0.5) & (np.abs(z - zb2) < 0.006)
print("топ: чашки (в 30 мм от вершины) — местная неровность ткани %.2f → %.2f мм; ложбинка на линии груди: ткань по центру на %.0f мм глубже вершин чашек (тело — на %.0f мм)" % (b0 * 1e3, b1 * 1e3, (P2[ctr][:, 1].min() - P2[apx][:, 1].min()) * 1e3 if ctr.any() and apx.any() else float("nan"), (P[ctr][:, 1].min() - P[apx][:, 1].min()) * 1e3 if ctr.any() and apx.any() else float("nan")))
top = finish("top", bm, P2, fabric("ny_sport_top", COL), P[:, 2] - z_hem); res["top_P"] = P2
# ширина бретели (кратчайшее расстояние между кромками выреза и проймы) — на спине и спереди
bP = P[bnd]; fsc_, fah_ = F_top(bP, "parts"); e_sc = np.abs(fsc_) < 0.0015; e_ah = np.abs(fah_) < 0.0015; bb_ = back(bP) > 0.5
def strap_w(zq, bq):
    A_ = bP[e_sc & (np.abs(bP[:, 2] - zq) < 0.008) & (bb_ == bq) & (bP[:, 0] > 0)]; B_ = bP[e_ah & (np.abs(bP[:, 2] - zq) < 0.04) & (bb_ == bq) & (bP[:, 0] > 0)]
    return float(cKDTree(B_).query(A_)[0].min()) if len(A_) and len(B_) else float("nan")
res["strap"] = [strap_w(z_sh - 0.05, True), strap_w(z_pit + 0.03, True), strap_w(z_sh - 0.05, False), strap_w(z_pit + 0.07, False)]
print("топ: ширина бретели — спина %.1f мм (у плеча) и %.1f мм (у подмышки); спереди %.1f и %.1f мм" % tuple(w_ * 1e3 for w_ in res["strap"]))
# ======================= ТРУСЫ
dom_leg = skin & (V[:, 2] > zc_e - 0.03) & (V[:, 2] < z_bt + 0.03) & (wa < 0.3) & (vm != 5)
bm = cut("трусы", F_leg, dom_leg); P, ed, bnd, bnb, M = arrays(bm); dev, nb_an, nb_all = refine_edge(P, bnd, bnb, M, F_leg); res["leg_dev"] = dev
print("трусы: кромка — %d граничных вершин (из них по кривым %d), макс. отклонение от кривой %.3f мм" % (nb_all, nb_an, dev * 1e3))
_, j = sd_body(P); N0 = NB[j].copy(); de = geo_dist(P, ed, bnd); bk = back(P); z = P[:, 2]; x_ = np.abs(P[:, 0])
gus = 1 - smz(z, zc + 0.005, zc + 0.03)                        # ластовица: ткань вплотную, между бёдрами отступ меньше
wfr = (1 - bk) * (1 - smz(x_, 0.115, 0.155)) * smz(z, zc + 0.02, zc + 0.045) * (1 - smz(z, zc + 0.17, zc + 0.21)) * smz(de, 0.004, 0.02)      # перед: ткань гладкая, паховые складки перекрыты
off = (OFF_E + (OFF - OFF_E) * smz(de, 0.0, 0.010)) * (1 - 0.4 * gus) + E("FRPAD", 0.0020) * wfr * (1 - smz(x_, 0.04, 0.07))
P0 = P + N0 * off[:, None]
CLD = E("CLD", 1.0); _zd = np.r_[zc + np.array([-0.03, 0.0, 0.02, 0.04, 0.07, 0.10, 0.13, 0.17, 0.21, 0.24]), z_bt + 0.02]; _sd = np.array([1.0, 1.0, 0.55, 0.28 * CLD, 0.25 * CLD, 0.17 * CLD, 0.10 * CLD, 0.07 * CLD, 0.15, 0.5, 1.0])
SzF = PchipInterpolator(_zd, _sd); wb = bk * (1 - smz(x_, 0.085, 0.115)) * smz(de, 0.004, 0.025) * smz(z, zc + 0.015, zc + 0.04) * smz(P0[:, 1], 0.075, 0.10)
fw = smz(de, 0.002, 0.018) * (1 - np.clip(3 * (wb + wfr), 0, 1)); h = fill(P0, N0, M, fw, int(E("LEGFILL", 60))); P1 = P0 + N0 * h[:, None]
# ягодицы: ткань повторяет их форму; впадина между ними сохраняется в уменьшенном виде, по центру внизу — мягкая неглубокая складка
def Dleg(zq): s_ = SzF(np.clip(zq, _zd[0], _zd[-1])); return s_, E("CLD0", 0.008), E("CREASE", 0.0035) * (1 - smz(zq, zc + 0.07, zc + 0.11)) * np.exp(-(x_ / 0.014) ** 2) * (s_ < 0.99)
P2, yaF = valley(P1, M, wb, Dleg, 1.0); P2 = obstacle(P2, off, np.nonzero(wb > 0)[0])
wgs = (1 - smz(z, zc + 0.02, zc + 0.045)) * (1 - smz(x_, 0.02, 0.04)) * smz(de, 0.002, 0.008)                    # ластовица: ткань гладкая, мелкие складки перекрыты (взгляд снизу)
P2, _, gs_ = hf_fit(P2, N0, M, wgs, off, E("GSR", 0.012), 4, 90.0, 0, gap_max=0.012)
P2, occ, gap_ = hf_fit(P2, N0, M, wfr, off, E("FRR", 0.035), 4, E("FRA", 15.0), 0, gap_max=0.025)
print("трусы: перед — паховые складки перекрыты, наибольший сдвиг ткани от тела %.0f мм; ластовица — %.0f мм" % (gap_ * 1e3, gs_ * 1e3))
leg = finish("leggings", bm, P2, fabric("ny_leggings", COL), np.full(len(P2), 1.0)); res["leg_P"] = P2
print("впадина между ягодицами по высотам: ткань по центру глубже вершин ягодиц / глубже ткани в 30 мм от центра (у тела — глубже вершин):")
for dz in (0.03, 0.05, 0.07, 0.09, 0.12, 0.16, 0.20):
    zq = zc + dz; s1 = (np.abs(P2[:, 2] - zq) < 0.005) & (bk > 0.5) & (x_ < 0.14); s0 = (np.abs(P[:, 2] - zq) < 0.005) & (bk > 0.5) & (x_ < 0.14)
    if s1.sum() < 5: continue
    G = P2[s1]; c1 = G[np.abs(G[:, 0]) < 0.006]; sh_ = G[np.abs(np.abs(G[:, 0]) - 0.03) < 0.005]; B_ = P[s0]; c2 = B_[np.abs(B_[:, 0]) < 0.006]
    if len(c1) and len(c2) and len(sh_): print("   пах%+4.0f мм: ткань %.1f / %.1f мм (тело %.1f мм)" % (dz * 1e3, (G[:, 1].max() - c1[:, 1].max()) * 1e3, (sh_[:, 1].max() - c1[:, 1].max()) * 1e3, (B_[:, 1].max() - c2[:, 1].max()) * 1e3))
# ======================= КОНТРОЛЬ
bfull = BVHTree.FromPolygons(V.tolist(), np.concatenate([pv[:, [0, 1, 2]], pv[:, [0, 2, 3]]]).tolist()); tot_bad = 0; near_body = np.nonzero(reg | skin)[0]
def inside_body(q):
    """Точка лежит внутри объёма тела (чётность пересечений луча с поверхностью, по трём направлениям)."""
    votes = 0
    for d in ((0.0, -1.0, 0.0), (0.577, -0.577, 0.577), (-0.6, -0.64, -0.48)):
        o_ = Vector(q); dv = Vector(d).normalized(); c = 0
        for _ in range(60):
            r = bfull.ray_cast(o_, dv)
            if r[0] is None: break
            c += 1; o_ = r[0] + dv * 1e-5
        votes += c % 2
    return votes >= 2
def control(nm, ob, Pg, label):
    dmin = 1e9; under = 0; bad_u = []; bad_p = []; excl = 0
    for p in Pg:
        r = bfull.find_nearest(Vector(p), 0.02)
        if r[0] is None: continue
        sd = (Vector(p) - r[0]).dot(r[1]); dmin = min(dmin, sd); under += sd <= 0
        if sd <= 0 and DBG: bad_u.append((round(float(p[0]), 3), round(float(p[1]), 3), round(float(p[2]), 3), round(sd * 1e3, 2)))
    mg = ob.data; mg.calc_loop_triangles(); bg = BVHTree.FromPolygons([v.co[:] for v in mg.vertices], [tr.vertices[:] for tr in mg.loop_triangles]); poke = 0; arm_min = 1e9
    for i in near_body:
        p = V[i]; r = bg.find_nearest(Vector(p), 0.02)
        if r[0] is None: continue
        dv = np.array(r[0]) - p; sd = float(dv @ Nn[i]); tang = np.linalg.norm(dv - sd * Nn[i])
        if tang <= 0.002 + 0.15 * abs(sd) and sd < 0:
            if inside_body(p + Nn[i] * 0.0005): excl += 1; continue          # эта точка кожи сама внутри тела (самопересечение сетки в складке) — не видна
            poke += 1
            if DBG: bad_p.append((round(float(p[0]), 3), round(float(p[1]), 3), round(float(p[2]), 3), round(sd * 1e3, 2), round(float(wa[i]), 2)))
        if wa[i] > 0.8: arm_min = min(arm_min, r[3])
    print("КОНТРОЛЬ %s (%s): мин. расстояние ткань–кожа %.2f мм; точек ткани под кожей %d; точек кожи сквозь ткань %d; рука–ткань не ближе %.1f мм" % (nm, label, dmin * 1e3, under, poke, arm_min * 1e3 if arm_min < 1e8 else float("nan")))
    if excl: print("   не учтено %d точек кожи, лежащих внутри самого тела (самопересечение сетки тела в складке)" % excl)
    if DBG: print("   ткань под кожей (x, y, z, мм):", bad_u[::max(1, len(bad_u) // 14)]); print("   кожа сквозь ткань (x, y, z, мм, w_arm):", bad_p[::max(1, len(bad_p) // 14)])
    return poke + under, dmin
for nm, ob in (("топ", top), ("трусы", leg)):
    key = "top_P" if ob is top else "leg_P"; control(nm, ob, res[key], "до доводки"); nf, npk, Pg = safety(ob); res[key] = Pg
    print("доводка %s: ткань отодвинута от кожи в %d точках, кожа под гранями ткани — %d случаев исправлено" % (nm, nf, npk)); nb_, dm_ = control(nm, ob, Pg, "итог"); tot_bad += nb_; res[key + "_dmin"] = dm_
print("ИТОГ бельё: нарушений %d; мин. расстояние ткань–кожа: топ %.2f мм, трусы %.2f мм; неровность кромок — топ %.3f мм, трусы %.3f мм; уровни (доли L): вырез спины %.3f, низ топа %.3f, верх трусов %.3f, бок %.3f" % (tot_bad, res["top_P_dmin"] * 1e3, res["leg_P_dmin"] * 1e3, res["top_dev"] * 1e3, res["leg_dev"] * 1e3, (z_sh - z_scb) / L, (z_sh - z_hem) / L, (z_sh - z_bt) / L, (z_sh - z_side) / L))
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=a[1])
