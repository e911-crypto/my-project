"""Одежда Нияры для зала: бесшовные лосины 7/8 с высокой посадкой (широкий пояс до талии, сзади V-шов со сборкой) и
облегающий кроп-топ на широких бретелях. Ткань строится по ВЫЧИСЛЕННОЙ поверхности тела (как under3.py): сдвиг по нормали,
кромки — разрез по аналитическим кривым, натяжение через узкие впадины (мембрана, выпуклые огибающие), гладкая панель
в развилке спереди и сзади. python gym_outfit.py -- posed.blend out.blend"""
import bpy, bmesh, sys, os, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
import scipy.sparse as sp
from scipy.sparse.csgraph import dijkstra
import scipy.ndimage as ndi
import scipy.sparse.linalg as spl
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
E = lambda k, d: float(os.environ.get(k, d))
for k_, v_ in (("FHEM", "0.387"), ("ROUGH", "0.50"), ("SHEEN", "0.45"), ("COL", "[156, 168, 92]"), ("LEGCOL", "[148, 160, 82]"), ("PZ0", "0.012"), ("PZ1", "0.040"), ("HB0", "0.025"), ("HB1", "0.035"), ("GLMU", "3.0"), ("CX0", "1.55"), ("CX1", "1.95"), ("KNA", "0.0008"), ("BH0", "0.05"), ("BH1", "0.08"), ("LHULL", "0")): os.environ.setdefault(k_, v_)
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
print("бок бедра: y = %.3f" % y_hs); print("уровни: плечо %.3f, пах %.3f, L = %.3f; линия груди %.3f (вершина |x| = %.3f), подмышка %.3f (y %.3f), пупок %.3f" % (z_sh, zc, L, zb2, x_ap, z_pit, y_pit, z_nav))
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
z_ank = float(J["shin.L_tail"][2]); reg = skin & (V[:, 2] > z_ank - 0.03) & (V[:, 2] < z_sh + 0.06); ri = np.nonzero(reg)[0]; VB, NB = V[ri], Nn[ri]; kdB = cKDTree(VB)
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
def sd_near(Q):
    """Точное расстояние до поверхности тела (со знаком по нормали грани), ближайшая точка и нормаль."""
    sd = np.empty(len(Q)); L_ = np.empty((len(Q), 3)); N_ = np.empty((len(Q), 3))
    for i, q in enumerate(Q):
        r = bvh.find_nearest(Vector(q))
        if r[0] is None: sd[i] = 1.0; L_[i] = q; N_[i] = (0, 0, 1); continue
        L_[i] = r[0]; N_[i] = r[1]; sd[i] = float((Vector(q) - r[0]).dot(r[1]))
    return sd, L_, N_
MDBG_MASK = None
def aniso(P, ed, kh, kv):
    """Веса рёбер ткани: трикотаж натянут сильнее по горизонтали (по окружности тела, kh) и по вертикали (kv) — по долям
    направления ребра; kh, kv задаются по вершинам (зоны) и усредняются на ребре."""
    d = P[ed[:, 1]] - P[ed[:, 0]]; l2 = np.maximum((d * d).sum(1), 1e-12); return 1.0 + 0.5 * (kh[ed[:, 0]] + kh[ed[:, 1]]) * d[:, 0] ** 2 / l2 + 0.5 * (kv[ed[:, 0]] + kv[ed[:, 1]]) * d[:, 2] ** 2 / l2
def obs_body(off):
    def f(Q, ii):
        sd, L_, N_ = sd_near(Q); return sd - off[ii], L_ + N_ * off[ii, None], N_
    return f
def obs_hull(Tg, x0, z0, g, act, tmask, off):
    """Препятствие «натянутая поверхность» y = T(x, z) (вид спереди) — только для вершин tmask и только там, где огибающая
    отличается от ткани (act); вместе с телом: действует то препятствие, к которому вершина ближе к нарушению."""
    fb = obs_body(off); T9 = np.where(np.isnan(Tg), 9.0, Tg); A9 = act.astype(float)
    sm = lambda A_, Q: ndi.map_coordinates(A_, [(Q[:, 0] - x0) / g, (Q[:, 2] - z0) / g], order=1, mode="nearest")
    def f(Q, ii):
        mb, Cb, Nb = fb(Q, ii); h = 0.002; T_ = sm(T9, Q); Tx = (sm(T9, Q + [h, 0, 0]) - sm(T9, Q - [h, 0, 0])) / (2 * h); Tz = (sm(T9, Q + [0, 0, h]) - sm(T9, Q - [0, 0, h])) / (2 * h)
        nrm = np.sqrt(1 + Tx ** 2 + Tz ** 2); s_ = (T_ - Q[:, 1]) / nrm; Nt = np.column_stack([Tx, -np.ones(len(Q)), Tz]) / nrm[:, None]
        on = tmask[ii] & (sm(A9, Q) > 0.5) & (T_ < 5.0) & (np.abs(Tx) < 6) & (np.abs(Tz) < 6); mt = np.where(on, s_, 1.0); Ct = Q - (s_)[:, None] * Nt
        use = mt < mb; return np.where(use, mt, mb), np.where(use[:, None], Ct, Cb), np.where(use[:, None], Nt, Nb)
    return f
def membrane(P, Pa, ed, mu, off, fix3, rounds=40, tag="", we=None, obs=None):
    """Натянутая ткань: минимум Σ|Pi − Pj|² + Σ mu_i |Pi − Pa_i|² (Pa — форма «по телу»); закреплённые координаты (fix3[i, k])
    не меняются; тело — препятствие (ткань не ближе off к коже), контакт без трения: прижатая вершина скользит по касательной
    плоскости тела. Начало — ткань лежит на теле; вершина, которую натяжение тянет от тела, отпускается; свободная вершина,
    ушедшая в тело, кладётся на тело. Над впадинами (ложбинка, складки, пах) ткань поднимается мостом."""
    n = len(P); we = np.ones(len(ed)) if we is None else we; A = sp.coo_matrix((np.r_[we, we], (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), shape=(n, n)).tocsr()
    Lp = (sp.diags(np.asarray(A.sum(1)).ravel()) - A).tocsr(); K3 = (sp.kron(Lp, sp.identity(3)) + sp.diags(np.repeat(mu, 3))).tocsr(); b3 = (mu[:, None] * Pa).ravel()
    mov = ~fix3.all(1); part = mov & fix3.any(1)                         # part — свободна не по всем осям (кромка выреза по центру)
    obs = obs or obs_body(off); ia = np.arange(n); m0, C0, N0_ = obs(P, ia); cons = mov & (m0 < 0.0005); C = np.where(cons[:, None], C0, P); Cn = N0_.copy(); X = P.copy(); hist = []
    def tang(nv):
        a_ = np.where(np.abs(nv[:, 2:3]) < 0.9, np.array([[0.0, 0.0, 1.0]]), np.array([[1.0, 0.0, 0.0]])); t1 = np.cross(nv, a_); t1 /= np.linalg.norm(t1, axis=1)[:, None]; return t1, np.cross(nv, t1)
    for rnd in range(rounds):
        rows, cols, vals = [], [], []; c = X.copy(); c[~mov] = P[~mov]; m = 0
        fr = np.nonzero(mov & ~cons & ~part)[0]                       # свободные: 3 степени
        for k in range(3): rows.append(3 * fr + k); cols.append(m + 3 * np.arange(len(fr)) + k); vals.append(np.ones(len(fr)))
        c[fr] = 0.0; m += 3 * len(fr)
        pr = np.nonzero(part & ~cons)[0]                               # частично закреплённые: свободные оси
        for k in range(3):
            q_ = pr[~fix3[pr, k]]; rows.append(3 * q_ + k); cols.append(m + np.arange(len(q_))); vals.append(np.ones(len(q_))); m += len(q_); c[q_, k] = 0.0
        c[pr] = np.where(fix3[pr], P[pr], c[pr])
        ci = np.nonzero(cons & ~part)[0]; t1, t2 = tang(Cn[ci]); c[ci] = C[ci]      # в контакте: 2 степени по касательной
        for tt in (t1, t2):
            for k in range(3): rows.append(3 * ci + k); cols.append(m + np.arange(len(ci))); vals.append(tt[:, k])
            m += len(ci)
        cp_ = np.nonzero(cons & part)[0]; c[cp_] = C[cp_]
        B = sp.coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(3 * n, m)).tocsc(); cf = c.ravel()
        Am = (B.T @ K3 @ B).tocsc(); rhs = B.T @ (b3 - K3 @ cf); qv = spl.splu(Am).solve(rhs); X = (B @ qv + cf).reshape(n, 3)
        # контакт: вершина возвращается на тело (касательная плоскость → поверхность)
        corr = 0.0
        if len(ci):
            mq, newC, Nq = obs(X[ci], ci); corr = float(np.abs(mq).max()); C[ci] = newC; Cn[ci] = Nq; X[ci] = newC
        fr2 = np.nonzero(mov & ~cons)[0]; nc = np.zeros(0, int)
        if len(fr2):
            mq, Cq, Nq = obs(X[fr2], fr2); viol = mq < -2e-5; nc = fr2[viol]; C[nc] = Cq[viol]; Cn[nc] = Nq[viol]; X[nc] = C[nc]
        ca = np.nonzero(cons)[0]; rel = np.zeros(0, int)
        if len(ca):
            force = -(K3 @ X.ravel() - b3).reshape(n, 3)[ca]; rel = ca[(force * Cn[ca]).sum(1) > E("REL", 2e-7)]
        cons[nc] = True; cons[rel] = False; hist.append((len(nc), len(rel), round(corr * 1e3, 2)))
        if not len(nc) and not len(rel) and corr < 2e-5: break
    sd, _, _ = sd_near(X[mov]); mv = np.linalg.norm(X - P, axis=1)
    if os.environ.get("MDBG") and MDBG_MASK is not None and len(MDBG_MASK) == n:
        ii = np.nonzero(MDBG_MASK)[0]; ii = ii[np.argsort(P[ii, 0])][::3]; f_ = -(K3 @ X.ravel() - b3).reshape(n, 3)[ii]; s_, _, nn_ = sd_near(X[ii])
        for i, fv, sv, nv_ in zip(ii, f_, s_, nn_):
            print("      P=(%+.3f %.3f %.3f) X=(%+.3f %.3f %.3f): конт %d fix %s mu %.4f sd %.1f мм f·n %.1e n %s" % (tuple(P[i]) + tuple(X[i]) + (cons[i], fix3[i].astype(int), mu[i], sv * 1e3, (fv * nv_).sum(), nv_.round(2))))
    print("   мембрана %s: кругов %d (новых контактов/отпущенных/поправка мм: %s … %s), в контакте %d из %d подвижных; ткань от тела: мин %.2f мм, макс %.0f мм; сдвиг вершин до %.0f мм" % (tag, rnd + 1, hist[:3], hist[-2:], int(cons.sum()), int(mov.sum()), sd.min() * 1e3, sd.max() * 1e3, mv.max() * 1e3))
    sd_bad = np.nonzero(mov)[0][sd < off[mov] - 0.0002]
    if len(sd_bad): print("   мембрана %s: вершин ближе отступа %d; примеры:" % (tag, len(sd_bad)), [tuple(X[i].round(3)) + (bool(cons[i]),) for i in sd_bad[:6]])
    return X, cons
def lenv(xv, yv):
    """Нижняя выпуклая огибающая точек (x, y) (y меньше — ближе к зрителю спереди), значения в xv."""
    o = np.argsort(xv); xs_, ys_ = xv[o], yv[o]; H = []
    for p_ in zip(xs_, ys_):
        while len(H) >= 2 and (H[-1][0] - H[-2][0]) * (p_[1] - H[-2][1]) - (H[-1][1] - H[-2][1]) * (p_[0] - H[-2][0]) <= 0: H.pop()
        H.append(p_)
    H = np.array(H); return np.interp(xv, H[:, 0], H[:, 1])
def front_hull(Pf, tris, zone, x0, x1, z0, z1, col_z=None, col_x=None, g=0.002, sig_=0.004, dome=None):
    """Натянутый перед вещи. Карта глубины ткани спереди D(x, z) (первое попадание луча — ткань, а не кожа); по каждой строке
    ткань не глубже прямой между выпуклостями (нижняя выпуклая огибающая по x — «от бедра к бедру», «между грудями»);
    в полосе col_z по каждому столбцу (|x| < col_x) — ещё и по z (мост от груди вниз к поясу топа). Возвращает сдвиг вперёд
    Δ(x, z) ≤ 0 (сглаженный, × zone) и карту D для определения видимого слоя."""
    xs_ = np.arange(x0, x1 + g / 2, g); zs_ = np.arange(z0, z1 + g / 2, g); D = np.full((len(xs_), len(zs_)), np.nan); bf = BVHTree.FromPolygons(Pf.tolist(), tris); dv = Vector((0, 1, 0))
    for i, x in enumerate(xs_):
        for k, zz in enumerate(zs_):
            o_ = Vector((x, -1.0, zz)); rf = bf.ray_cast(o_, dv)
            if rf[0] is None: continue
            rb = bvh.ray_cast(o_, dv)
            if rb[0] is None or rf[3] <= rb[3] + 1e-4: D[i, k] = rf[0].y
    T = D.copy(); Tdome = None
    if dome is not None:                                           # гладкий купол над мелкими выступами (шар радиуса R катится по ткани спереди)
        R, wfun = dome[0], dome[1]; r_ = int(round(R / g)); yy, xx = np.mgrid[-r_:r_ + 1, -r_:r_ + 1]; d2 = (xx ** 2 + yy ** 2) * g * g; fp = d2 <= R * R; b = np.where(fp, np.sqrt(np.maximum(R * R - d2, 0)) - R, 0.0)
        Tf = np.where(np.isnan(T), 9.0, T); Td = -ndi.grey_dilation(-Tf, footprint=fp, structure=b); wd = wfun(xs_[:, None], zs_[None, :])
        gx_, gz_ = np.gradient(np.where(np.isnan(T), np.nanmax(T), T), g); wd = wd * (1 - smz(np.hypot(gx_, gz_), E("DOMESL0", 1.5), E("DOMESL1", 2.5)))      # не на боковом контуре
        bump_ = np.where(np.isnan(T) | (wd < 0.5), 0.0, T - Td); T = np.where(np.isnan(T), T, T + wd * np.maximum(np.minimum(Td - T, 0.0), -E("DOMEMAX", 0.015)))
        print("   купол R = %.0f мм: выступ ткани над гладкой поверхностью был до %.1f мм" % (R * 1e3, bump_.max() * 1e3))
    Tdome = T.copy()
    for k in range(len(zs_)):
        v = ~np.isnan(D[:, k])
        if v.sum() >= 3: T[v, k] = np.minimum(T[v, k], lenv(xs_[v], T[v, k]))
    if col_z is not None:                                        # col_x — вес вертикальной огибающей по x (плавно убывает к краю груди)
        kz = (zs_ >= col_z[0]) & (zs_ <= col_z[1])
        for i, x in enumerate(xs_):
            wc_ = float(col_x(abs(x)))
            if wc_ <= 0: continue
            v = kz & ~np.isnan(T[i])
            if v.sum() >= 3: T[i, v] = T[i, v] + wc_ * (np.minimum(T[i, v], lenv(zs_[v], T[i, v])) - T[i, v])
    vv = (~np.isnan(D)).astype(float); s_ = sig_ / g; gs = lambda A_: ndi.gaussian_filter(np.where(np.isnan(D), 0.0, A_), s_) / np.maximum(ndi.gaussian_filter(vv, s_), 1e-6)
    if dome is not None and len(dome) > 2:                         # скругление — со своей (более широкой) зоной, мосты — с зоной zone
        ds = np.minimum(gs(Tdome - D), 0.0) * dome[2](xs_[:, None], zs_[None, :]) + np.minimum(gs(T - Tdome), 0.0) * zone(xs_[:, None], zs_[None, :])
    else: ds = np.minimum(gs(T - D), 0.0) * zone(xs_[:, None], zs_[None, :])
    samp = lambda A, Q: ndi.map_coordinates(A, [(Q[:, 0] - x0) / g, (Q[:, 2] - z0) / g], order=1, mode="nearest")
    return ds, D, samp, float(np.nanmax(np.where(np.isnan(D), np.nan, D - T)) if (~np.isnan(D)).any() else 0.0), (D + ds, x0, z0, g, ds < -E("HACT", 0.0005))
def apply_hull(P, ed, bnd, M, ds, D, samp, zone_v, layer_tol=0.003):
    """Видимый спереди слой ткани сдвигается вперёд на Δ; скрытые участки — плавно (гармоническая интерполяция сдвига по сетке,
    нуль на кромках вне зоны и вдали от зоны)."""
    n = len(P); Dv = samp(np.nan_to_num(D, nan=9.0), P); lay = (np.abs(P[:, 1] - Dv) < layer_tol) & (zone_v > 0); dv = samp(ds, P)
    known = lay | (zone_v < 0.01) | (bnd & ~lay); val = np.where(lay, dv, 0.0); F = np.nonzero(~known)[0]; K = np.nonzero(known)[0]
    A = sp.coo_matrix((np.ones(2 * len(ed)), (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), shape=(n, n)).tocsr(); Lp = (sp.diags(np.asarray(A.sum(1)).ravel()) - A).tocsr()
    if len(F): val[F] = spl.splu(Lp[F][:, F].tocsc()).solve(-Lp[F][:, K] @ val[K])
    Q = P.copy(); Q[:, 1] += np.minimum(val, 0.0); return Q, lay
def pocket_flatten(Q, M, bnd, lay, box, D, ds, samp, rings=6, iters=400, tag=""):
    """Карман под нависающей грудью (вершины ткани, у которых луч вперёд упирается в тело ближе 80 мм): вершины кармана
    кладутся на натянутую поверхность y = D + Δ и расправляются по ней (сглаживание по x, z; глубина берётся с поверхности);
    область — карман с соседями в пределах box, края области закреплены; шаг, уводящий вершину с карты, отменяется."""
    D9 = np.nan_to_num(D, nan=9.0); Yt = lambda R_: samp(D9 + ds, R_); valid = lambda R_: samp(np.isnan(D).astype(float), R_) < 0.01
    cand = np.nonzero(box & ~lay & ~bnd)[0]; hid = np.zeros(len(Q), bool)
    for i in cand:
        r = bvh.ray_cast(Vector(Q[i] + np.array([0.0, -0.001, 0.0])), Vector((0, -1, 0)), 0.08); hid[i] = r[0] is not None
    reg_ = hid.astype(float)
    for _ in range(rings): reg_ = np.maximum(reg_, M @ reg_)
    inner = (reg_ > 0) & box & ~bnd & valid(Q); R_ = np.nonzero(inner)[0]
    Rf = R_[(M @ (~inner).astype(float))[R_] < 1e-9]
    Q = Q.copy(); Q[R_, 1] = np.minimum(Q[R_, 1], Yt(Q[R_]))
    for _ in range(iters):
        A_ = M @ Q; nx = 0.5 * Q[Rf, 0] + 0.5 * A_[Rf, 0]; nz = 0.5 * Q[Rf, 2] + 0.5 * A_[Rf, 2]; T_ = np.column_stack([nx, Q[Rf, 1], nz]); ok = valid(T_)
        Q[Rf[ok], 0] = nx[ok]; Q[Rf[ok], 2] = nz[ok]; Q[Rf, 1] = np.minimum(Yt(Q[Rf]), Q[Rf, 1] + 0.0)
    print("   карман %s: скрытых вершин %d, расправлено %d" % (tag, int(hid.sum()), len(Rf)))
    return Q
def hull_pass(P2, P_anchor, ed, bnd, M, tris, zone, frame, col_z, col_x, front_v, keep_y, mu_h, off, tag, dome=None):
    """Натянутый перед: видимый спереди слой ткани — на выпуклые огибающие (по строкам и, в полосе col_z, по столбцам),
    скрытые участки — плавный сдвиг, затем натяжение ткани с закреплённым видимым слоем (тело — препятствие)."""
    ds, D, samp, dip, _ = front_hull(P2, tris, zone, *frame, col_z=col_z, col_x=col_x, dome=dome)
    zv = front_v * (np.maximum(zone(P2[:, 0], P2[:, 2]), dome[2](P2[:, 0], P2[:, 2])) if dome is not None and len(dome) > 2 else zone(P2[:, 0], P2[:, 2])); Ph, lay = apply_hull(P2, ed, bnd & ~keep_y, M, ds, D, samp, zv)
    print("%s: натянутый перед — провал ткани за огибающей был до %.0f мм; видимый слой %d вершин; сдвиг вперёд до %.0f мм" % (tag, dip * 1e3, int(lay.sum()), (P2 - Ph)[:, 1].max() * 1e3))
    fx = np.repeat((bnd | lay | (zv < 0.01))[:, None], 3, 1); fx[keep_y & ~lay, 1] = False      # вне зоны (и с почти нулевым весом) ткань не трогается
    X, _ = membrane(Ph, Ph, ed, np.full(len(P2), mu_h), off, fx, tag=tag + ": скрытые участки", rounds=25)
    return X
def pocket_bridge(P, tris, M, ed, bnd, off, region, D=0.012, rings=5, mu=0.02, tag=""):
    """Карман ткани в острой складке (два слоя ткани смотрят друг на друга ближе D): слои вытягиваются мембраной на мост
    между краями кармана; тело — препятствие."""
    tr = np.asarray(tris); P = P.copy()
    for rnd in range(7):
        fn = np.cross(P[tr[:, 1]] - P[tr[:, 0]], P[tr[:, 2]] - P[tr[:, 0]]); Nv = np.zeros_like(P)
        for k in range(3): np.add.at(Nv, tr[:, k], fn)
        Nv /= np.linalg.norm(Nv, axis=1)[:, None] + 1e-12; bf = BVHTree.FromPolygons(P.tolist(), tr.tolist()); pk = np.zeros(len(P))
        for i in np.nonzero(region & ~bnd)[0]:
            r = bf.ray_cast(Vector(P[i] + Nv[i] * 2e-4), Vector(Nv[i]), D)
            if r[0] is not None: pk[i] = 1.0
        n0 = int(pk.sum())
        if not n0: break
        for _ in range(rings): pk = np.maximum(pk, (M @ pk > 0).astype(float))
        mv = (pk > 0) & ~bnd; fx = np.repeat(~mv[:, None], 3, 1); X = P.copy(); im = np.nonzero(mv)[0]
        for it in range(240):
            X[im] = 0.15 * X[im] + 0.85 * (M @ X)[im]
            if it % 8 == 7 or it > 232: sd, nn = sd_env(X[im]); X[im] += np.maximum(off[im] - sd, 0.0)[:, None] * nn
        print("%s: карман в складке — %d вершин (с окрестностью %d), вытянуты на мост, сдвиг до %.1f мм" % (tag, n0, int(mv.sum()), np.linalg.norm(X - P, axis=1).max() * 1e3)); P = X
    return P
def unfold(bm, P, M, bnd, off, thr=40.0, rings=3, iters=12, passes=4, tag=""):
    """Местное расправление: вокруг рёбер с изломом больше thr° сетка ткани сглаживается (тело — препятствие, ткань не ближе off)."""
    P = P.copy(); hist = []
    for ps in range(passes):
        for v, c in zip(bm.verts, P): v.co = c
        bm.normal_update(); bad = np.zeros(len(P))
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.link_faces[0].normal.length > 1e-9 and e.link_faces[1].normal.length > 1e-9 and e.link_faces[0].normal.angle(e.link_faces[1].normal) > np.radians(thr): bad[e.verts[0].index] = bad[e.verts[1].index] = 1.0
        hist.append(int(bad.sum()))
        if not bad.any(): break
        for _ in range(rings): bad = np.maximum(bad, M @ bad)
        ix = np.nonzero((bad > 0) & ~bnd)[0]
        for _ in range(iters):
            P[ix] = 0.5 * P[ix] + 0.5 * (M @ P)[ix]; sd, L_, N_ = sd_near(P[ix]); lo = sd < off[ix]; P[ix[lo]] = L_[lo] + N_[lo] * off[ix[lo], None]
    print("   расправление %s: вершин у изломов > %.0f° по проходам: %s" % (tag, thr, hist))
    return P
def crease_round(P, M, wmask, off, iters=40, tag=""):
    """Скругление острых складок малым радиусом: в зоне wmask сетка сначала только сглаживается (ткань выходит из складки),
    затем вершины, ушедшие под кожу, одним шагом возвращаются на отступ; выпуклые места остаются на теле."""
    P = P.copy(); ix = np.nonzero(wmask > 0)[0]; w_ = wmask[ix][:, None]
    for _ in range(iters): P[ix] += 0.5 * w_ * ((M @ P)[ix] - P[ix])
    for _ in range(3):
        sd, nn = sd_env(P[ix]); lo = sd < off[ix]; P[ix[lo]] += ((off[ix] - sd)[lo])[:, None] * nn[lo]      # опора — наружная поверхность тела (без глубины складок)
    for _ in range(2):
        sd, L_, N_ = sd_near(P[ix]); lo = sd < off[ix]; P[ix[lo]] = L_[lo] + N_[lo] * off[ix[lo], None]
    print("   скругление складок %s: вершин в зоне %d, возвращено на отступ %d" % (tag, len(ix), int(lo.sum())))
    return P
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
    b.inputs["Base Color"].default_value = lin(col); b.inputs["Roughness"].default_value = E("ROUGH", 0.70)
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
bust = (1 - bk) * smz(z, zb2 - 0.085, zb2 - 0.045) * (1 - smz(z, zb2 + 0.035, zb2 + 0.075)) * smz(de, 0.006, 0.03) * smz(-N0[:, 1], 0.35, 0.65)      # только передняя поверхность груди (не в складках)       # зона чашек: ткань плотнее, отступ больше, гладкая
off = OFF_E + (OFF - OFF_E) * smz(de, 0.0, 0.010) + E("CUP", 0.0020) * bust
P0 = P + N0 * off[:, None]
wz = (1 - bk) * smz(z, zb2 - E("UB0", 0.125), zb2 - E("UB1", 0.095)) * (1 - smz(z, zb2 + 0.04, zb2 + 0.08)) * smz(de, 0.004, 0.02)      # зона груди
wsp = bk * (1 - smz(x_, 0.03, 0.06)) * smz(de, 0.012, 0.045)                                      # спина: ложбинка позвоночника
fw = smz(de, 0.006, 0.035) * (1 - np.clip(wz * 3, 0, 1)); h = fill(P0, N0, M, fw, int(E("TOPFILL", 60))); P1 = P0 + N0 * h[:, None]

# грудь: натянутая мембрана — трикотаж натянут по окружности груди (перекрывает ложбинку прямой) и по вертикали под грудью
# (мост над складкой под грудью); у низа топа ткань прилегает к рёбрам. Спина: ложбинка позвоночника перекрыта так же.
# Кромки, лежащие поперёк ложбинок (вырез в центре груди, низ топа и вырез над позвоночником), свободны по глубине.
fsc_, _ = F_top(P, "parts"); neck = bnd & (np.abs(fsc_) < 0.0015) & (bk < 0.5) & (x_ < x_ap * E("NKX", 0.95)) & (z < z_sh - 0.03)
spn = bnd & (bk > 0.5) & (x_ < E("SPX", 0.045)); yfree = neck | spn
nc_ = (1 - bk) * (1 - smz(x_, x_ap * 0.70, x_ap * 0.95)) * smz(z, zb2, zb2 + 0.03)
wB = (1 - bk) * (1 - smz(x_, x_ap + E("BX0", 0.040), x_ap + E("BX1", 0.075))) * smz(z, z_hem + E("HB0", 0.015), z_hem + E("HB1", 0.055)) * (1 - smz(z, z_sh - 0.10, z_sh - 0.06))
wB = wB * np.maximum(smz(de, 0.004, 0.02), nc_)
wS = bk * (1 - smz(x_, 0.05, 0.08)) * (1 - smz(z, z_scb - 0.01, z_scb + 0.01))                 # спина у позвоночника (ниже выреза)
wT = np.maximum(wB, wS); muB = np.minimum(E("BMU", 0.0008) + 0.05 * ((1 - wT) / np.maximum(wT, 1e-3)) ** 2, 1e3)
fixB = np.repeat((bnd | (wT < 1e-3))[:, None], 3, 1); fixB[yfree, 1] = False
weB = aniso(P, ed, E("KH", 6.0) * wT, E("KV", 4.0) * wB * (1 - smz(z, zb2 - 0.01, zb2 + 0.02)))
P2, consB = membrane(P1, P1, ed, muB, off, fixB, tag="грудь и спина", we=weB)
trisT = [[v.index for v in f_.verts] for f_ in bm.faces]; trisT = [tr[:3] for tr in trisT] + [[tr[0], tr[2], tr[3]] for tr in trisT if len(tr) == 4] + [[tr[0], tr[3], tr[4]] for tr in trisT if len(tr) == 5]
zoneT = lambda xg, zg: (1 - smz(np.abs(xg), x_ap + E("BH0", 0.0), x_ap + E("BH1", 0.045))) * smz(zg, z_hem + E("HB0", 0.015), z_hem + E("HB1", 0.050)) * (1 - smz(zg, z_sh - 0.10, z_sh - 0.06))
P2 = hull_pass(P2, P1, ed, bnd, M, trisT, zoneT, (-0.19, 0.19, z_hem - 0.01, z_sh - 0.04), (z_hem + E("HB0", 0.015), zb2 + 0.02), lambda ax_: 1 - smz(ax_, x_ap * E("CX0", 0.45), x_ap * E("CX1", 1.05)), (1 - bk), neck, 0.002, off, "топ",
    dome=(E("DOMER", 0.015), lambda xg, zg: smz(zg, zb2 - 0.10, zb2 - 0.07) * (1 - smz(zg, zb2 + 0.05, zb2 + 0.075)) * (1 - smz(np.abs(xg), x_ap + E("DOMEX0", 0.035), x_ap + E("DOMEX1", 0.060))),
          lambda xg, zg: (1 - smz(np.abs(xg), x_ap + E("DZX0", 0.040), x_ap + E("DZX1", 0.065))) * smz(zg, zb2 - E("DZZ0", 0.055), zb2 - E("DZZ1", 0.030)) * (1 - smz(zg, zb2 + 0.055, zb2 + 0.08))))
nk_ = neck & (x_ < 0.01); print("топ: кромка выреза по центру отходит от груди на %.0f мм (перекрывает ложбинку)" % ((sd_near(P2[nk_])[0].max() if nk_.any() else 0) * 1e3))
ub_ = (bk < 0.5) & (np.abs(x_ - x_ap) < 0.008) & (z < zb2 - 0.02) & (z > z_hem + 0.01); print("топ: под грудью ткань отходит от тела до %.0f мм (мост над складкой)" % ((sd_near(P2[ub_])[0].max() if ub_.any() else 0) * 1e3))
ctr = (x_ < 0.006) & (bk < 0.5) & (np.abs(z - zb2) < 0.006); apx = (np.abs(x_ - x_ap) < 0.012) & (bk < 0.5) & (np.abs(z - zb2) < 0.006)
print("топ: ложбинка на линии груди: ткань по центру на %.0f мм глубже вершин груди (тело — на %.0f мм)" % ((P2[ctr][:, 1].min() - P2[apx][:, 1].min()) * 1e3 if ctr.any() and apx.any() else float("nan"), (P[ctr][:, 1].min() - P[apx][:, 1].min()) * 1e3 if ctr.any() and apx.any() else float("nan")))
top_de = de.copy()
for _ in range(8): top_de = np.where(bnd, 0.0, M @ top_de)          # ровная линия строчки вдоль кромок
zlat = (1 - bk) * smz(x_, E("LTX0", 0.045), E("LTX1", 0.07)) * (1 - smz(x_, 0.155, 0.175)) * smz(z, z_hem + E("HB0", 0.025) + 0.001, z_hem + E("HB0", 0.025) + 0.011) * (1 - smz(z, zb2 - 0.012, zb2 + 0.008)) * ~bnd
P2, _, lt_ = hf_fit(P2, N0, M, zlat, off, E("LTR", 0.035), 4, E("LTA", 35.0), 300, hid_mask=np.ones(len(P2), bool), gap_max=E("LTG", 0.035))
print("топ: устье складки под грудью сбоку перекрыто дугой R = %.0f мм, только наружу (ткань отошла до %.1f мм)" % (E("LTR", 0.035) * 1e3, lt_ * 1e3))
P2 = pocket_bridge(P2, trisT, M, ed, bnd, off, (bk < 0.5) & (z > z_hem + 0.004) & (z < zb2 + 0.01), tag="топ")
P2 = unfold(bm, P2, M, bnd, off, tag="топ")
wnk = (1 - bk) * (1 - smz(x_, 0.10, 0.13)) * (1 - smz(de, 0.03, 0.05)) * (z > zb2 + 0.01); ink = np.nonzero((wnk > 0.01) & ~bnd)[0]; P2_0 = P2.copy()
for it in range(int(E("NKSM", 40))):
    P2[ink] += 0.6 * wnk[ink, None] * ((M @ P2)[ink] - P2[ink])
    if it % 5 == 4 or it == int(E("NKSM", 40)) - 1: sd_, nn_ = sd_env(P2[ink]); P2[ink] += np.maximum(off[ink] - sd_, 0.0)[:, None] * nn_
print("топ: кромка выреза спереди выровнена (сдвиг до %.1f мм)" % (np.linalg.norm(P2 - P2_0, axis=1).max() * 1e3))
top = finish("top", bm, P2, fabric("ny_sport_top", COL), P[:, 2] - z_hem); res["top_P"] = P2
# ширина бретели (кратчайшее расстояние между кромками выреза и проймы) — на спине и спереди
bP = P[bnd]; fsc_, fah_ = F_top(bP, "parts"); e_sc = np.abs(fsc_) < 0.0015; e_ah = np.abs(fah_) < 0.0015; bb_ = back(bP) > 0.5
def strap_w(zq, bq):
    A_ = bP[e_sc & (np.abs(bP[:, 2] - zq) < 0.008) & (bb_ == bq) & (bP[:, 0] > 0)]; B_ = bP[e_ah & (np.abs(bP[:, 2] - zq) < 0.04) & (bb_ == bq) & (bP[:, 0] > 0)]
    return float(cKDTree(B_).query(A_)[0].min()) if len(A_) and len(B_) else float("nan")
res["strap"] = [strap_w(z_sh - 0.05, True), strap_w(z_pit + 0.03, True), strap_w(z_sh - 0.05, False), strap_w(z_pit + 0.07, False)]
print("топ: ширина бретели — спина %.1f мм (у плеча) и %.1f мм (у подмышки); спереди %.1f и %.1f мм" % tuple(w_ * 1e3 for w_ in res["strap"]))
# ======================= ШОРТЫ-ВЕЛОСИПЕДКИ (объект «leggings»)
z_top7 = z_nav + E("WTOP", 0.045); z_wb = z_top7 - E("WBAND", 0.065); z_h7 = zc - E("INSEAM", 0.070); TOPV, TVX = E("TOPV", 0.055), E("TVX", 0.10)
def z_topV(P_):
    """Верхний край: опускание по окружности тела (спереди DF, сбоку DS, сзади DB — по Y) и сзади V-мыс к началу
    межъягодичной складки: TOPV·(1 − |x|/TVX)^VPOW (VPOW > 1 — дуги, круто сходящиеся к центру)."""
    yy = P_[:, 1]; DS_ = E("DS", 0.0); drop = DS_ + (E("DF", 0.0) - DS_) * sig((E("YF", -0.02) - yy) / E("YW", 0.025)) + (E("DROPB", 0.0) - DS_) * sig((yy - E("YB", 0.10)) / E("YW", 0.025))
    vf = E("TOPVF", 0.0) * sig((E("YVF", -0.03) - yy) / 0.015) * np.maximum(0.0, 1 - np.abs(P_[:, 0]) / E("TVXF", 0.16)) ** E("VPOWF", 3.0)     # спереди — такой же V-мыс (мельче)
    return z_top7 - drop - vf - TOPV * sig((yy - 0.02) / 0.015) * np.maximum(0.0, 1 - np.abs(P_[:, 0]) / TVX) ** E("VPOW", 1.0)
def F_legg(P_, w=None): return np.minimum(z_topV(P_) - P_[:, 2], P_[:, 2] - z_h7)
dom_g = skin & (V[:, 2] > z_h7 - 0.03) & (V[:, 2] < z_top7 + 0.03) & (wa < 0.3) & (vm != 5)
print("лосины: верх %.3f (на %.0f мм выше пупка), пояс %.0f мм, низ %.3f (шаговый шов %.0f мм)" % (z_top7, (z_top7 - z_nav) * 1e3, (z_top7 - z_wb) * 1e3, z_h7, (zc - z_h7) * 1e3))
bm = cut("лосины", F_legg, dom_g); P, ed, bnd, bnb, M = arrays(bm); dev, nb_an, nb_all = refine_edge(P, bnd, bnb, M, F_legg); res["leg_dev"] = dev
print("лосины: кромка — %d граничных вершин (из них по кривым %d), макс. отклонение от кривой %.3f мм" % (nb_all, nb_an, dev * 1e3))
_, j = sd_body(P); N0 = NB[j].copy(); de = geo_dist(P, ed, bnd); bk = back(P); z = P[:, 2]; x_ = np.abs(P[:, 0])
# зона соприкосновения ног (внутренняя сторона бёдер и колени): отступ и толщина меньше, чтобы ткань двух ног не пересекалась
skV = V[skin]; kdLt = cKDTree(skV[skV[:, 0] < -0.0005]); kdRt = cKDTree(skV[skV[:, 0] > 0.0005])
gapv = np.where(P[:, 0] > 0, kdLt.query(P)[0], kdRt.query(P)[0]); cz = (1 - smz(gapv, 0.004, 0.009)) * (z < zc + 0.045)
bkl = sig((P[:, 1] - 0.06) / 0.01) * (z > zc)                                                     # задняя сторона таза
z_wbv = z_topV(P) - E("WBAND", 0.065)                                                         # нижний край пояса повторяет V-мыс
band = smz(z, z_wbv - 0.001, z_wbv + 0.001)
gus = (1 - smz(z, zc + 0.005, zc + 0.03)) * (1 - smz(x_, 0.03, 0.05))
off = (OFF_E + (OFF - OFF_E) * smz(de, 0.0, 0.010)) * (1 - 0.62 * cz) * (1 - 0.4 * gus) + E("WBPAD", 0.0004) * band
P0 = P + N0 * off[:, None]
wfr = (1 - bkl) * (1 - smz(x_, 0.09, 0.13)) * smz(z, zc + 0.02, zc + 0.045) * (1 - smz(z, zc + 0.17, zc + 0.21)) * smz(de, 0.004, 0.02)
CLD = E("CLD", 1.0); _zd = np.r_[zc + np.array([-0.03, 0.0, 0.02, 0.04, 0.07, 0.10, 0.13, 0.17, 0.21, 0.24]), z_top7 + 0.02]; FOL = E("FOLLOW", 0.88); _sd = np.array([1.0, 1.0, FOL, FOL, FOL, FOL, FOL, FOL, max(FOL, 0.15), max(FOL, 0.5), 1.0])
SzF = PchipInterpolator(_zd, _sd); wb = bk * (1 - smz(x_, 0.085, 0.115)) * smz(de, 0.004, 0.025) * smz(z, zc + 0.015, zc + 0.04) * smz(P0[:, 1], 0.075, 0.10)
gfz = (bk > 0.5) * smz(z, zc - 0.11, zc - 0.07) * (1 - smz(z, zc + 0.09, zc + 0.13)) * smz(x_, 0.012, 0.025)          # ягодицы и складка под ними — ткань по телу
fw = smz(de, 0.002, 0.018) * (1 - cz) * (1 - np.clip(3 * (wb + wfr), 0, 1)) * (1 - gfz); h = fill(P0, N0, M, fw, int(E("LEGFILL", 60))); P1 = P0 + N0 * h[:, None]
fwc = (1 - smz(z, zc + 0.03, zc + 0.05)) * (1 - smz(x_, 0.02, 0.035)) * (z > zc - 0.01); hc_ = fill(P1, N0, M, fwc, int(E("ROOFFILL", 300))); P1 = P1 + N0 * hc_[:, None]
print("лосины: складка в своде под промежностью заполнена (ткань приподнята до %.1f мм)" % (hc_.max() * 1e3))
# мост над пупком: внутри круга радиуса 14 мм ткань — натянутая поверхность по окружающей ткани (гармоническая), не ближе отступа к коже
fr_n = (V[:, 1] < 0) & skin & (np.abs(V[:, 0]) < 0.012) & (np.abs(V[:, 2] - z_nav) < 0.02); kn_ = np.nonzero(fr_n)[0][np.argmax(V[fr_n][:, 1])]; nvc = V[kn_]
dn_ = np.hypot(P[:, 0] - nvc[0], P[:, 2] - nvc[2]); inn = (dn_ < E("NAVR", 0.014)) & (P[:, 1] < 0) & ~bnd
nA = sp.coo_matrix((np.ones(2 * len(ed)), (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), shape=(len(P), len(P))).tocsr(); nL = (sp.diags(np.asarray(nA.sum(1)).ravel()) - nA).tocsr()
Fi = np.nonzero(inn)[0]; Ki = np.nonzero(~inn)[0]
if len(Fi) == 0: inn[np.argmin(dn_)] = True; Fi = np.nonzero(inn)[0]; Ki = np.nonzero(~inn)[0]     # пупок выше края лосин
lu_ = spl.splu(nL[Fi][:, Fi].tocsc())
for k in range(3): P1[Fi, k] = lu_.solve(-nL[Fi][:, Ki] @ P1[Ki, k])
sdn, Ln_, Nn_ = sd_near(P1[Fi]); lo_ = sdn < off[Fi]; P1[Fi[lo_]] = Ln_[lo_] + Nn_[lo_] * off[Fi[lo_], None]
gapn = nvc[1] - P1[Fi][np.argmin(np.hypot(P1[Fi, 0] - nvc[0], P1[Fi, 2] - nvc[2])), 1]
print("лосины: мост над пупком — ткань над дном впадины на %.1f мм (впадина тела %.0f мм)" % (gapn * 1e3, (nvc[1] - np.median(V[skin & (np.hypot(V[:, 0] - nvc[0], V[:, 2] - nvc[2]) < 0.025) & (np.hypot(V[:, 0] - nvc[0], V[:, 2] - nvc[2]) > 0.018) & (V[:, 1] < 0)][:, 1])) * 1e3))
# ягодицы: ткань повторяет их форму, впадина между ними — умеренная (как в V24)
def Dleg(zq): s_ = SzF(np.clip(zq, _zd[0], _zd[-1])); return s_, E("CLD0", 0.008), E("CREASE", 0.0035) * (1 - smz(zq, zc + E("CRZ0", 0.07), zc + E("CRZ1", 0.11))) * np.exp(-(x_ / 0.014) ** 2) * (s_ < 0.99)
P2, yaF = valley(P1, M, wb, Dleg, 1.0); P2 = obstacle(P2, off, np.nonzero(wb > 0)[0])
def slot_gap(P2, g0=E("SLOTG", 0.0016), rounds=40):
    """Узкая щель впадины: ткань левой и правой стенок не ближе g0 (луч вдоль нормали ткани к противоположной стенке);
    где ближе — ткань поднимается наружу (назад) ровно до этой ширины."""
    tq_ = [[v.index for v in f_.verts] for f_ in bm.faces]; tr = np.asarray([q[:3] for q in tq_] + [[q[0], q[2], q[3]] for q in tq_ if len(q) == 4]); sl = np.nonzero((bk > 0.5) & (x_ < 0.03) & (z > zc - 0.02) & ~bnd)[0]; tot = np.zeros(len(P2)); n0 = None; lo = []
    for r in range(rounds):
        fn = np.cross(P2[tr[:, 1]] - P2[tr[:, 0]], P2[tr[:, 2]] - P2[tr[:, 0]]); Nv = np.zeros_like(P2)
        for k in range(3): np.add.at(Nv, tr[:, k], fn)
        Nv /= np.linalg.norm(Nv, axis=1)[:, None] + 1e-12; bf = BVHTree.FromPolygons(P2.tolist(), tr.tolist()); lo = []
        for i in sl:
            if abs(P2[i, 0]) < 0.0008: continue
            for sg_ in (1.0, -1.0):
                h = bf.ray_cast(Vector(P2[i] + sg_ * N0[i] * 1e-5), Vector(sg_ * N0[i]), g0)
                if h[0] is not None and (np.sign(h[0][0]) != np.sign(P2[i, 0]) or abs(h[0][0]) < 0.0008): lo.append(i); break
        if n0 is None: n0 = len(lo)
        if not lo: break
        lift = np.zeros(len(P2)); lift[lo] = 0.0003
        for _ in range(4): lift = np.maximum(lift, 0.6 * (M @ lift))
        P2[:, 1] += lift; tot += lift
    print("лосины: узкая щель впадины — ткань стенок не ближе %.1f мм (сближенных вершин было %d, подъём до %.1f мм; осталось %d)" % (g0 * 1e3, n0, tot.max() * 1e3, len(lo)))
    return P2
P2 = slot_gap(P2)
# перед в паху: натянутая мембрана и выпуклые огибающие — гладко, без провала и без складки по центру
yref_ = np.interp(z, [zc + 0.10, zc + 0.16], [E("YCR", 0.05), y_hs]); frP = (1 - sig((P[:, 1] - yref_) / 0.012)) * (z > zc - 0.03)
wF = frP * (1 - smz(x_, E("PX0", 0.09), E("PX1", 0.13))) * smz(z, zc - 0.01, zc + 0.01) * (1 - smz(z, zc + 0.17, zc + 0.22))
wG = (1 - smz(z, zc + E("GZ0", 0.030), zc + E("GZ1", 0.050))) * (1 - smz(x_, 0.035, 0.055)) * (z > zc - 0.005)
wP = np.maximum(wF, wG); muP = np.minimum(E("PMU", 0.0005) + 0.05 * ((1 - wP) / np.maximum(wP, 1e-3)) ** 2, 1e3)
weP = aniso(P, ed, E("KHP", 6.0) * wF, E("KVP", 2.0) * wF)
fixP = np.repeat((bnd | (wP < 1e-3))[:, None], 3, 1); P2a = P2.copy()
P2, consP = membrane(P2, P2a, ed, muP, off, fixP, tag="перед лосин", we=weP)
trisP = [[v.index for v in f_.verts] for f_ in bm.faces]; trisP = [tr[:3] for tr in trisP] + [[tr[0], tr[2], tr[3]] for tr in trisP if len(tr) == 4] + [[tr[0], tr[3], tr[4]] for tr in trisP if len(tr) == 5]
zoneP = lambda xg, zg: (1 - smz(np.abs(xg), 0.150, 0.170)) * smz(zg, zc + E("PZ0", -0.005), zc + E("PZ1", 0.015)) * (1 - smz(zg, zc + 0.20, zc + 0.26))
if E("LHULL", 1.0) > 0: P2 = hull_pass(P2, P2a, ed, bnd, M, trisP, zoneP, (-0.175, 0.175, zc - 0.012, zc + 0.27), None, None, frP, np.zeros(len(P2), bool), 0.002, off, "лосины")
wR = (((z < zc + 0.045) & (x_ < 0.03)) | ((bk > 0.5) & (z > zc - 0.05) & (z < zc + 0.06) & (x_ > 0.015) & (x_ < 0.17))) & ~bnd
P2, _ = membrane(P2, P2.copy(), ed, np.where(wR, np.where(bk > 0.5, E("GLMU", 3.0), 0.03), 1e3), off, np.repeat((~wR)[:, None], 3, 1), tag="свод и складка под ягодицами", rounds=25)
cc_ = (x_ < 0.004) & (P[:, 1] < 0.0) & (np.abs(z - (zc + 0.045)) < 0.006)
if cc_.any(): print("   отладка: перед по центру на пах+45 мм — вершин %d, y ткани %.1f мм (до натяжки %.1f мм)" % (int(cc_.sum()), P2[cc_, 1].min() * 1e3, P2a[cc_, 1].min() * 1e3))
zfk = frP * (1 - smz(x_, E("FKX0", 0.12), E("FKX1", 0.16))) * smz(z, zc - 0.012, zc + 0.004) * (1 - smz(z, z_wb - 0.02, z_wb + 0.005)) * ~bnd
P2, _, fk_ = hf_fit(P2, N0, M, zfk, off, E("FKR", 0.060), 4, E("FKA", 10.0), 0, gap_max=E("FKG", 0.03))
print("лосины: развилка спереди сглажена шаром R = %.0f мм, только наружу (ткань отошла до %.1f мм)" % (E("FKR", 0.060) * 1e3, fk_ * 1e3))
if E("GG", 0) > 0:                       # паховые линии спереди: ткань ложится в канавку тела (тело — препятствие)
    fz_ = zc + E("GA", 0.315) * np.sqrt(np.maximum(x_ - E("GX0", 0.015), 0)); gz_ = np.exp(-((z - fz_) / (1.6 * E("GWI", 0.008))) ** 2) * smz(x_, 0.035, 0.055) * (1 - smz(x_, 0.17, 0.21)) * (P2[:, 1] < y_hs) * ~bnd
    ig_ = np.nonzero(gz_ > 0.02)[0]; sdg, Lg, Ng = sd_near(P2[ig_]); tg = Lg + Ng * off[ig_, None]; P2[ig_] += gz_[ig_, None] * (tg - P2[ig_])
    for _ in range(3): P2[ig_] = 0.5 * P2[ig_] + 0.5 * (M @ P2)[ig_]
    P2 = obstacle(P2, off, ig_); print("лосины: паховые линии — ткань прижата к телу (%d вершин)" % len(ig_))
P2 = unfold(bm, P2, M, bnd, off, tag="лосины")
P2 = slot_gap(P2)
P2 = pocket_bridge(P2, trisP, M, ed, bnd, off, (bk > 0.5) & (z > zc - 0.09) & (z < zc + 0.08) & (x_ > 0.025), D=E("GLPK", 0.005), rings=3, tag="лосины (складка под ягодицами)")
z_st = z_top7 - TOPV - E("WBAND", 0.065); z_mid = 0.5 * (zc + z_st)
# рельеф в материале: пояс (двойной слой, строчка по нижнему краю, сзади V), шов по центру сзади со сборкой, строчка подгибки низа
seam = np.exp(-(P[:, 0] / 0.0009) ** 2) * bkl * (z < z_wbv) * smz(z, zc + 0.02, zc + 0.05)
ruch = np.exp(-x_ / E("RUCHW", 0.018)) * bkl * smz(z, zc + 0.03, zc + 0.07) * (1 - smz(z, z_wbv - 0.03, z_wbv - 0.002)) * (1 - seam)
seamm = bkl * (z < z_wbv + 0.002) * smz(z, z_mid - 0.005, z_mid + 0.01)
gattrs = {"bandx": P[:, 0], "band": band, "bandv": z - z_wbv, "seamx": P[:, 0], "seamm": seamm, "ruch": ruch * (1 - np.exp(-(P[:, 0] / 0.002) ** 2)), "ruch_s": z + E("RUCHK", 0.35) * x_, "hemv": z - z_h7 - 0.012}
def gym_fabric(name, col):
    """Трикотаж нейлон/спандекс: матовый с лёгким анизотропным блеском; мелкая вязаная ячейка ~0,5 мм; на поясе рубчик ~2,5 мм;
    швы и строчки — канавки (центральный шов сзади, швы по внутренней стороне ног, двойная строчка пояса, низа и кромок топа)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; lin = lambda c: tuple((x / 255) ** 2.2 for x in c) + (1,)
    b.inputs["Base Color"].default_value = lin(col)
    for k, v in (("Sheen Weight", E("SHEEN", 0.25)), ("Sheen Roughness", 0.4), ("Specular IOR Level", 0.38), ("Anisotropic", 0.3)):
        try: b.inputs[k].default_value = v
        except Exception: pass
    A_ = lambda nm: (lambda n_: (setattr(n_, "attribute_name", nm), n_)[1])(nt.nodes.new("ShaderNodeAttribute")).outputs["Fac"]
    def mth(op, a_, b_=None):
        n_ = nt.nodes.new("ShaderNodeMath"); n_.operation = op
        for k, x in enumerate((a_, b_)):
            if x is None: continue
            if isinstance(x, (int, float)): n_.inputs[k].default_value = x
            else: nt.links.new(x, n_.inputs[k])
        return n_.outputs[0]
    gl = lambda a_, w_, sh=0.0: mth("EXPONENT", mth("MULTIPLY", mth("POWER", mth("DIVIDE", mth("SUBTRACT", a_, sh), w_), 2.0), -1.0))
    nt.links.new(mth("ADD", mth("MULTIPLY", A_("band"), 0.08), E("ROUGH", 0.52)), b.inputs["Roughness"])
    hgt = mth("MULTIPLY", mth("MULTIPLY", mth("ADD", mth("SINE", mth("MULTIPLY", mth("ARCTAN2", A_("bandy"), A_("bandx")), 400.0)), 1.0), 0.18), A_("band"))      # рубчик пояса
    for g_, k in ((mth("MULTIPLY", gl(A_("seamx"), 0.0009), A_("seamm")), -0.6), (mth("MULTIPLY", gl(A_("insv"), 0.0010), A_("legm")), -0.5),
                  (mth("MULTIPLY", gl(A_("bandv"), 0.0008), A_("legm2")), -0.4), (mth("MULTIPLY", gl(A_("bandv"), 0.0008, 0.004), A_("legm2")), -0.4),
                  (mth("MULTIPLY", gl(A_("hemv"), 0.0008), A_("legm2")), -0.35), (mth("MULTIPLY", gl(A_("hemv"), 0.0008, -0.004), A_("legm2")), -0.35),
                  (mth("MULTIPLY", gl(A_("edged"), 0.0008, 0.004), A_("topm")), -0.4), (mth("MULTIPLY", gl(A_("edged"), 0.0008, 0.008), A_("topm")), -0.4)):
        hgt = mth("ADD", hgt, mth("MULTIPLY", g_, k))
    tc = nt.nodes.new("ShaderNodeTexCoord"); sx = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sx.inputs[0]); kw = 2 * np.pi / E("KNIT", 0.0009); kc = 2 * np.pi / E("KNITC", 0.0008)
    sq = lambda o_: mth("POWER", mth("SINE", mth("MULTIPLY", o_, kw)), 2.0)
    wale = mth("MULTIPLY", mth("ADD", sq(sx.outputs[0]), sq(sx.outputs[1])), 0.5)                               # столбики петель (вертикальные)
    course = mth("ADD", mth("MULTIPLY", mth("SINE", mth("ADD", mth("MULTIPLY", sx.outputs[2], kc), mth("MULTIPLY", mth("SINE", mth("MULTIPLY", sx.outputs[0], kw)), 1.2))), 0.3), 0.7)   # ряды (ёлочка петель)
    knit = mth("MULTIPLY", wale, course)
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = E("KNITS", 1.0); bp.inputs["Distance"].default_value = E("KNITD", 0.0005); nt.links.new(knit, bp.inputs["Height"])
    hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Color"].default_value = lin(col); nt.links.new(mth("ADD", mth("MULTIPLY", knit, E("KNITV", 0.16)), 1.0 - E("KNITV", 0.16) * 0.6), hs.inputs["Value"]); nt.links.new(hs.outputs[0], b.inputs["Base Color"])
    bp2 = nt.nodes.new("ShaderNodeBump"); bp2.inputs["Strength"].default_value = 1.0; bp2.inputs["Distance"].default_value = E("RUCHD", 0.0011); nt.links.new(hgt, bp2.inputs["Height"]); nt.links.new(bp.outputs[0], bp2.inputs["Normal"])
    nt.links.new(bp2.outputs[0], b.inputs["Normal"]); return m
def densify(ob, lev=1):
    """Дробление сетки ткани (Catmull–Clark, 1 уровень, применяется): плотность под мелкие складки. Возвращает вершины и нормали."""
    ms = ob.modifiers.new("sub", "SUBSURF"); ms.levels = lev; dgx = bpy.context.evaluated_depsgraph_get(); mn = bpy.data.meshes.new_from_object(ob.evaluated_get(dgx)); ob.modifiers.remove(ms); ob.data = mn
    nq = len(mn.vertices); Q = np.empty(nq * 3, np.float32); mn.vertices.foreach_get("co", Q); Nq = np.empty(nq * 3, np.float32); mn.vertex_normals.foreach_get("vector", Nq)
    for pg in mn.polygons: pg.use_smooth = True
    return Q.reshape(-1, 3).astype(float), Nq.reshape(-1, 3).astype(float)
def setco(ob, Q): ob.data.vertices.foreach_set("co", Q.astype(np.float32).ravel()); ob.data.update()
# швы по внутренней стороне ног: линия по середине внутренней поверхности каждой ноги
zk_ = float(J["thigh.L_tail"][2]); lg_ = (P[:, 0] > 0) & (z < zc - 0.01); zb_ = np.arange(z_h7 - 0.01, zc, 0.01)
xcb = np.array([P[lg_ & (np.abs(z - q) < 0.008)][:, 0].mean() for q in zb_]); ycb = np.array([P[lg_ & (np.abs(z - q) < 0.008)][:, 1].mean() for q in zb_])
okb_ = np.isfinite(xcb); XC = lambda zq: np.interp(zq, zb_[okb_], xcb[okb_]); YC = lambda zq: np.interp(zq, zb_[okb_], ycb[okb_])
gattrs.update({"bandy": P[:, 1] - 0.03, "insv": np.hypot(P[:, 1] - YC(z), 3 * np.maximum(x_ - XC(z), 0.0)) + (z > zc - 0.01), "legm": (z < zc - 0.01).astype(float), "legm2": np.ones(len(P))})
for v, c in zip(bm.verts, P2): v.co = c
for f_ in bm.faces: f_.smooth = True
mL = bpy.data.meshes.new("leggings"); bm.to_mesh(mL); bm.free(); leg = bpy.data.objects.new("leggings", mL); bpy.context.scene.collection.objects.link(leg); mL.materials.append(gym_fabric("ny_leggings", tuple(json.loads(os.environ["LEGCOL"]))))
for nm, val in gattrs.items(): at = mL.attributes.new(nm, 'FLOAT', 'POINT'); at.data.foreach_set("value", val.astype(np.float32))
vgr = leg.vertex_groups.new(name="thick")
thw = np.round(np.minimum(1 - 0.5 * cz, np.where((z < zc + 0.045) & (x_ < 0.03), np.where((x_ < 0.016) & (z > zc - 0.01) & (z < zc + 0.05) & (P[:, 1] > 0.02), 0.01, np.where(z > zc - 0.015, 0.08, 0.25)), np.where((bk > 0.5) & (x_ < 0.015) & (z < zc + 0.09), 0.08, 1.0))), 2)
for wv in np.unique(thw): vgr.add([int(i) for i in np.nonzero(thw == wv)[0]], float(wv), 'REPLACE')
Q, Nq = densify(leg, int(E("LEGSUB", 2))); qx = np.abs(Q[:, 0]); qz = Q[:, 2]; qb = sig((Q[:, 1] - 0.06) / 0.01) * (qz > zc); qwb = z_topV(Q) - E("WBAND", 0.065); wav = lambda ph: 0.5 * (1 - np.cos(ph))
# сборка сзади: частые складки-лучи от шва вниз-в стороны, сильнее у шва, к краям ягодиц и к середине их высоты сходят на нет
ruA = E("RUA", 0.0042) * (0.45 + 0.55 * np.exp(-qx / 0.03)) * (1 - smz(qx, E("RUX0", 0.055), E("RUX1", 0.085))) * qb * smz(qz, z_mid - 0.005, z_mid + 0.03) * (1 - smz(qz, qwb - 0.008, qwb - 0.001)) * (1 - np.exp(-(Q[:, 0] / E("RUSEAM", 0.006)) ** 2))
s_ru = qz + (0.55 + 5.0 * qx) * qx                                                                   # лучи: от шва вниз и в стороны, расходятся веером
ph_ru = 2 * np.pi * s_ru / E("RUL", 0.0088) + 1.0 * np.sin(2 * np.pi * s_ru / 0.037) + 0.5 * np.sin(2 * np.pi * s_ru / 0.061 + 1.3)      # шаг 6–12 мм, неравномерный
ruA = ruA * (0.75 + 0.25 * np.sin(55.0 * qx + 2 * np.pi * s_ru / 0.05 + 0.7))
dsp = ruA * wav(ph_ru) ** 1.3
rz_ = np.nonzero(ruA > 1e-5)[0]; opp_ = np.nonzero((qx < 0.03) & (qz > zc) & (Q[:, 1] > 0.03) & (qx > 0.0005))[0]; kdo_ = cKDTree(Q[opp_]); gap_ = np.full(len(Q), 1.0)
dk_, ik_ = kdo_.query(Q[rz_], k=12)
for c_ in range(12):
    qo_ = Q[opp_[ik_[:, c_]]]; vv_ = qo_ - Q[rz_]; dd_ = np.linalg.norm(vv_, axis=1) + 1e-12; ok_ = (np.sign(qo_[:, 0]) != np.sign(Q[rz_, 0])) & (np.abs((vv_ * Nq[rz_]).sum(1)) / dd_ > 0.6)
    gap_[rz_] = np.where(ok_, np.minimum(gap_[rz_], dd_), gap_[rz_])
lim_ = np.clip(0.5 * gap_ - 0.0008, 0.0, None); nlim_ = int((dsp > lim_).sum()); dsp = np.minimum(dsp, lim_)
print("лосины: сборка у узкой части впадины ограничена зазором до другой стенки (%d вершин)" % nlim_)
inst = 1.0 / (1.0 / E("RUL", 0.0088) + np.array([-1, 1]) * (1.0 / 0.037 + 0.5 / (2 * np.pi) * 2 * np.pi / 0.061))
# складки сжатия: под коленом сзади (поперечные), на сгибе бедра спереди (вдоль паховой линии)
lgq = qz < zc - 0.01; kn = E("KNA", 0.0011) * lgq * smz(Q[:, 1] - YC(qz), 0.0, 0.025) * np.exp(-((qz - zk_) / 0.028) ** 2); dsp += kn * wav(2 * np.pi * qz / 0.008)
hp = E("HPA", 0.0) * (0.55 + 0.45 * np.sin(61.0 * qz + 23.0 * Q[:, 0])) * (Q[:, 1] < 0.0) * smz(qz, zc + 0.03, zc + 0.06) * (1 - smz(qz, zc + 0.11, zc + 0.15)) * smz(qx, 0.04, 0.07) * (1 - smz(qx, 0.13, 0.16)); dsp += hp * wav(2 * np.pi * (qz - 0.9 * qx + 0.004 * np.sin(40.0 * qx)) / 0.012)
dsp *= np.where(qz < zc - 0.005, smz(Nq[:, 0] * np.sign(Q[:, 0]), -0.5, 0.0), 1.0)          # на внутренней стороне ног (ноги рядом) складок нет
Q = Q + Nq * dsp[:, None]; setco(leg, Q)
print("лосины: сетка раздроблена до %d вершин; сборка сзади — складки до %.1f мм (шаг %.0f–%.0f мм), под коленом до %.1f мм, на сгибе бедра до %.1f мм" % (len(Q), ruA.max() * 1e3, inst[1] * 1e3, inst[0] * 1e3, kn.max() * 1e3, hp.max() * 1e3))
sd = leg.modifiers.new("solid", "SOLIDIFY"); sd.thickness = E("THICK", 0.0006); sd.offset = 1.0; sd.use_even_offset = True; sd.vertex_group = "thick"; sd.thickness_vertex_group = 0.0
mt_ = gym_fabric("ny_sport_top", tuple(json.loads(os.environ["COL"]))); top.data.materials.clear(); top.data.materials.append(mt_)
top_P0 = res["top_P"]; top.modifiers.remove(top.modifiers["solid"]); Qt, Nt = densify(top)
me_t = top.data; npl = len(me_t.polygons); ek = {}
for pg in me_t.polygons:
    for e_ in pg.edge_keys: ek[e_] = ek.get(e_, 0) + 1
be_ = np.array([k for k, c in ek.items() if c == 1]); A_e, B_e = Qt[be_[:, 0]], Qt[be_[:, 1]]; sm_ = []
for s_ in np.linspace(0, 1, 9): sm_.append(A_e + (B_e - A_e) * s_)
bs_ = np.concatenate(sm_); bs_ = bs_[bs_[:, 2] > z_hem + 0.004]                 # кромки выреза и пройм (низ — резинка, отдельно)
deq = cKDTree(bs_).query(Qt)[0]; zbt = z_hem + E("TBAND", 0.035); bandq = 1 - smz(Qt[:, 2], zbt - 0.001, zbt + 0.001); bindq = (1 - smz(deq, 0.0085, 0.0105)) * (Qt[:, 2] > zbt + 0.004)
for nm, val in (("edged", np.where(Qt[:, 2] > zbt + 0.004, deq, 1.0)), ("topm", np.ones(len(Qt))), ("band", bandq), ("bandx", Qt[:, 0]), ("bandy", Qt[:, 1] - 0.0), ("bandv", Qt[:, 2] - zbt), ("legm2", np.ones(len(Qt))), ("hemv", Qt[:, 2] - z_hem - 0.008)):
    at = top.data.attributes.new(nm, 'FLOAT', 'POINT'); at.data.foreach_set("value", val.astype(np.float32))
Qt = Qt + Nt * (E("TBANDT", 0.0005) * (1 - smz(Qt[:, 2], zbt - 0.004, zbt + 0.003)) + E("TBIND", 0.0004) * bindq)[:, None]
print("топ: резинка снизу %.0f мм (рубчик, строчка), окантовка выреза и пройм — %d вершин" % (E("TBAND", 0.035) * 1e3, int((bindq > 0.5).sum())))
ap = E("APA", 0.0) * smz(np.abs(Qt[:, 0]), x_ap + 0.025, x_ap + 0.05) * np.exp(-((Qt[:, 2] - (z_pit - 0.03)) / 0.03) ** 2) * (Qt[:, 1] < 0.05); Qt = Qt + Nt * (ap * 0.5 * (1 - np.cos(2 * np.pi * (Qt[:, 2] + 0.6 * Qt[:, 1]) / 0.008)))[:, None]; crz = (Qt[:, 1] < 0.0) * smz(Qt[:, 2], zb2 - 0.085, zb2 - 0.07) * (1 - smz(Qt[:, 2], zb2 - 0.015, zb2)) * smz(np.abs(Qt[:, 0]), 0.05, 0.07)
eq = np.empty(len(top.data.edges) * 2, np.int32); top.data.edges.foreach_get("vertices", eq); eq = eq.reshape(-1, 2); Aq = sp.coo_matrix((np.ones(len(eq) * 2), (np.r_[eq[:, 0], eq[:, 1]], np.r_[eq[:, 1], eq[:, 0]])), shape=(len(Qt), len(Qt))).tocsr()
Mq = sp.diags(1.0 / np.maximum(np.asarray(Aq.sum(1)).ravel(), 1)) @ Aq; iq = np.nonzero(crz > 0.02)[0]
for _ in range(int(E("CRELAX", 15))):          # в устье складки — выравнивание сетки вдоль поверхности (без вырожденных треугольников на ребре)
    dq = (Mq @ Qt)[iq] - Qt[iq]; dq -= (dq * Nt[iq]).sum(1)[:, None] * Nt[iq]; Qt[iq] += 0.5 * crz[iq, None] * dq
setco(top, Qt); res["top_P"] = Qt
sdt = top.modifiers.new("solid", "SOLIDIFY"); sdt.thickness = E("THICK", 0.0006); sdt.offset = 1.0; sdt.use_even_offset = True
twt = np.round(1 - 0.92 * (Qt[:, 1] < 0.0) * smz(Qt[:, 2], zb2 - 0.085, zb2 - 0.07) * (1 - smz(Qt[:, 2], zb2 - 0.015, zb2)) * smz(np.abs(Qt[:, 0]), 0.05, 0.07), 2); vgt = top.vertex_groups.new(name="thick")       # в устье складки под грудью сбоку — один слой
for wv in np.unique(twt): vgt.add([int(i) for i in np.nonzero(twt == wv)[0]], float(wv), 'REPLACE')
sdt.vertex_group = "thick"; sdt.thickness_vertex_group = 0.0; sdt.use_even_offset = False
print("топ: сетка раздроблена до %d вершин; складки у подмышки до %.1f мм" % (len(Qt), ap.max() * 1e3))
res["leg_P"] = Q; print("лосины: вершин %d; зона соприкосновения ног: %d вершин (отступ %.1f мм, толщина %.1f мм)" % (len(P2), int((cz > 0.5).sum()), OFF * 0.38 * 1e3, E("THICK", 0.0006) * 0.5 * 1e3))
print("впадина между ягодицами по высотам: ткань по центру глубже вершин ягодиц / глубже ткани в 30 мм от центра (у тела — глубже вершин):")
for dz in (0.03, 0.05, 0.07, 0.09, 0.12, 0.16, 0.20):
    zq = zc + dz; s1 = (np.abs(P2[:, 2] - zq) < 0.005) & (bk > 0.5) & (x_ < 0.14); s0 = (np.abs(P[:, 2] - zq) < 0.005) & (bk > 0.5) & (x_ < 0.14)
    if s1.sum() < 5: continue
    G = P2[s1]; c1 = G[np.abs(G[:, 0]) < 0.006]; sh_ = G[np.abs(np.abs(G[:, 0]) - 0.03) < 0.005]; B_ = P[s0]; c2 = B_[np.abs(B_[:, 0]) < 0.006]
    if len(c1) and len(c2) and len(sh_): print("   пах%+4.0f мм: ткань %.1f / %.1f мм (тело %.1f мм)" % (dz * 1e3, (G[:, 1].max() - c1[:, 1].max()) * 1e3, (sh_[:, 1].max() - c1[:, 1].max()) * 1e3, (B_[:, 1].max() - c2[:, 1].max()) * 1e3))
# ======================= ПАНЕЛИ ВНИЗУ (спереди: нижние ~7 см — одна гладкая выпуклая поверхность от бедра до бедра; сзади — над входом в щель)
def low_panel(name, side, z_lo, z_edge, z_full, z_hi, hw_lo, xlim, mat, xblend=None):
    """Гладкая выпуклая панель поверх ткани (вид спереди side = +1, сзади −1): по каждой строке — выпуклая огибающая ткани
    (ниже кромки — кожи бёдер) между точками касания, сглаженная; вверху (z_full → z_hi) плавно переходит в саму ткань;
    ниже кромки ткани (z_edge → z_lo) сходит клином к бёдрам (полуширина hw_lo). Панель на 0,3 мм впереди наружной
    поверхности ткани и не ближе отступа к коже."""
    dgl = bpy.context.evaluated_depsgraph_get(); ml = leg.evaluated_get(dgl).to_mesh(); ml.calc_loop_triangles()
    bL = BVHTree.FromPolygons([v.co[:] for v in ml.vertices], [tr.vertices[:] for tr in ml.loop_triangles]); g = 0.001
    xs_ = np.arange(-xlim, xlim + g / 2, g); zs_ = np.arange(z_lo, z_hi + g / 2, g); Q = np.full((len(xs_), len(zs_)), np.nan); FAB = np.zeros(Q.shape, bool); dv = Vector((0, side, 0))
    for i, x in enumerate(xs_):
        for k, zz in enumerate(zs_):
            o_ = Vector((x, -side * 1.0, zz)); rf = bL.ray_cast(o_, dv); rb = bvh.ray_cast(o_, dv)
            if rf[0] is not None and (rb[0] is None or rf[3] <= rb[3] + 1e-5): Q[i, k] = side * rf[0].y; FAB[i, k] = True
            elif rb[0] is not None: Q[i, k] = side * rb[0].y - E("PSKIN", 0.0008)            # кожа бёдер ниже кромки: с отступом
    xl = np.full(len(zs_), np.nan); xr = np.full(len(zs_), np.nan); H = np.full(Q.shape, np.nan)
    for k, zz in enumerate(zs_):
        if zz >= z_edge:
            fi = np.nonzero(FAB[:, k])[0]
            if len(fi) < 3: continue
            xl[k], xr[k] = xs_[fi.min()], xs_[fi.max()]
    ke = np.nonzero(~np.isnan(xl))[0]; k_e = ke.min(); xc_ = 0.5 * (xl[k_e] + xr[k_e]); hw_e = 0.5 * (xr[k_e] - xl[k_e])
    for k, zz in enumerate(zs_):
        if k < k_e:                                                    # клин ниже кромки ткани
            hw = hw_lo + (hw_e - hw_lo) * (zz - z_lo) / max(zs_[k_e] - z_lo, 1e-6); xl[k], xr[k] = xc_ - hw, xc_ + hw
    xl = ndi.gaussian_filter1d(np.nan_to_num(xl, nan=0.0), 2.5) + E("PIN", 0.0006); xr = ndi.gaussian_filter1d(np.nan_to_num(xr, nan=0.0), 2.5) - E("PIN", 0.0006)
    for k, zz in enumerate(zs_):
        m_ = (xs_ >= xl[k] - 0.002) & (xs_ <= xr[k] + 0.002) & ~np.isnan(Q[:, k]) & (FAB[:, k] | (zz < z_edge + 0.002))
        if m_.sum() >= 3: H[m_, k] = lenv(xs_[m_], Q[m_, k])
    v = ~np.isnan(H); Hs = ndi.gaussian_filter(np.where(v, H, 0), 2.5) / np.maximum(ndi.gaussian_filter(v.astype(float), 2.5), 1e-6)
    if xblend is None: exc = np.where(v, Hs - H, -1.0).max(); Hs = Hs - max(exc, 0.0) - 0.0003                       # сглаженная огибающая — целиком впереди
    else: Hs = np.where(v, np.minimum(Hs, H), Hs) - 0.0003                                          # без общего сдвига: края сливаются с тканью
    Fv = FAB & ~np.isnan(Q) & (np.nan_to_num(Q - H, nan=0.0) < E("PVIS", 0.006)); Ds = ndi.gaussian_filter(np.where(Fv, Q, 0), 1.5) / np.maximum(ndi.gaussian_filter(Fv.astype(float), 1.5), 1e-6)
    Df = np.minimum(Ds, np.where(Fv, Q, Ds)) - 0.0003; w_ = (1 - smz(zs_, z_full, z_hi))[None, :] * np.ones((len(xs_), 1))
    if xblend is not None: w_ = w_ * (1 - smz(np.abs(xs_), xblend[0], xblend[1]))[:, None] * smz(zs_, z_lo, z_lo + E("PZB", 0.012))[None, :]
    Pz = Hs + (1 - w_) * (np.where(Fv, Df, Hs) - Hs)
    Pz = np.minimum(Pz, np.where(np.isnan(Q), Pz, Q - 0.0003))
    samp_ = lambda A, x, zz: ndi.map_coordinates(np.nan_to_num(A, nan=float(np.nanmax(A))), [[(x - xs_[0]) / g], [(zz - zs_[0]) / g]], order=1, mode="nearest")[0]
    NC = int(E("PCOL", 120)); verts = []
    for k, zz in enumerate(zs_):
        for j in range(NC + 1):
            x = xl[k] + (xr[k] - xl[k]) * j / NC; verts.append((x, side * samp_(Pz, x, zz), zz))
    faces = [(k * (NC + 1) + j, k * (NC + 1) + j + 1, (k + 1) * (NC + 1) + j + 1, (k + 1) * (NC + 1) + j) for k in range(len(zs_) - 1) for j in range(NC)]
    if side < 0: faces = [f_[::-1] for f_ in faces]
    m = bpy.data.meshes.new(name); m.from_pydata(verts, [], faces); m.update()
    for pg in m.polygons: pg.use_smooth = True
    ob = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(ob); m.materials.append(mat)
    nrm = np.array([pg.normal[:] for pg in m.polygons]); print("%s: строк %d, столбцов %d; нормали к зрителю %.0f%%; ширина внизу %.0f мм, у кромки ткани %.0f мм, вверху %.0f мм" % (name, len(zs_), NC, 100 * float((nrm[:, 1] * -side > 0).mean()), (xr[0] - xl[0]) * 1e3, (xr[k_e] - xl[k_e]) * 1e3, (xr[-1] - xl[-1]) * 1e3))
    return ob, np.array(verts)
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
for nm, ob in (("топ", top), ("лосины", leg)):
    key = "top_P" if ob is top else "leg_P"; control(nm, ob, res[key], "до доводки"); nf, npk, Pg = safety(ob); res[key] = Pg
    print("доводка %s: ткань отодвинута от кожи в %d точках, кожа под гранями ткани — %d случаев исправлено" % (nm, nf, npk)); nb_, dm_ = control(nm, ob, Pg, "итог"); tot_bad += nb_; res[key + "_dmin"] = dm_
print("ИТОГ одежда для зала: нарушений %d; мин. расстояние ткань–кожа: топ %.2f мм, лосины %.2f мм; неровность кромок — топ %.3f мм, лосины %.3f мм; низ топа %.0f мм ниже линии груди" % (tot_bad, res["top_P_dmin"] * 1e3, res["leg_P_dmin"] * 1e3, res["top_dev"] * 1e3, res["leg_dev"] * 1e3, (zb2 - z_hem) * 1e3))
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=a[1])
