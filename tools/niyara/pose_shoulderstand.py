"""Поза Нияры «стойка на лопатках» (сарвангасана) на коврике: углы суставов подбираются решателем по контактам
(затылок, плечи/верх спины, плечевые части рук и локти — на коврике; ладони — на спине; подбородок касается груди),
одежда деформируется теми же весами, волосы укладываются по силе тяжести (pose_hair.py), контакты проверяются числом.
python pose_shoulderstand.py -- src.blend dst.blend        (src — фигура в исходной стойке со спортивным комплектом)"""
import bpy, bmesh, sys, os, json, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work")
import pose_fk as PF, pose_common as PC, pose_hair as PH, reomlib as RL, time
T0 = time.time()
from pose_fk import RX, RY, RZ, rot, rotvec, mirror, I3
a = sys.argv[sys.argv.index("--") + 1:]; E = os.environ.get
ZM = 0.006; MAT_W, MAT_L = 0.61, 1.83                       # коврик: толщина, ширина, длина
TILT = float(E("TILT", 77.0))                                # наклон нижней части корпуса к полу, град
bpy.ops.wm.open_mainfile(filepath=a[0])
HSHIFT = np.zeros(3)
if "hair" in bpy.data.objects:
    _ho = bpy.data.objects["hair"]; HSHIFT = np.array(_ho.matrix_world.translation[:]); _ho.data.transform(_ho.matrix_world); _ho.matrix_world = Matrix.Identity(4)
if "hair_t" in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects["hair_t"])
o = bpy.data.objects["cm_reom"]; B = PC.Body(o); rig = B.rig; co = B.co; W = rig.Wd; ix = rig.idx; n = len(co); J = rig.J; nrm0 = B.nrm
gar = [bpy.data.objects[k] for k in ("top", "leggings") if k in bpy.data.objects]
for g_ in gar:                                               # ткань — плотнее (2 ступени сглаживающего деления в исходной стойке): прилегает под кистью и на опоре
    sd_m = [m for m in g_.modifiers if m.type == 'SOLIDIFY']; sb_m = [m for m in g_.modifiers if m.type == 'SUBSURF']
    for m in sd_m: m.show_viewport = False
    for m in sb_m: m.levels = int(E("GARSUB", 2))
    dg0 = bpy.context.evaluated_depsgraph_get(); nm_ = bpy.data.meshes.new_from_object(g_.evaluated_get(dg0)); old_ = g_.data; g_.data = nm_
    for m in sd_m: m.show_viewport = True
    for m in sb_m: m.levels = 1; m.render_levels = 1
    print("ткань %s: вершин %d → %d" % (g_.name, len(old_.vertices), len(nm_.vertices)))
dg = bpy.context.evaluated_depsgraph_get()
def ev_mesh(ob):
    dg_ = bpy.context.evaluated_depsgraph_get(); m = ob.evaluated_get(dg_).to_mesh(); m.calc_loop_triangles()
    V = np.array([v.co[:] for v in m.vertices]); Tr = np.array([t.vertices[:] for t in m.loop_triangles]); N = np.array([v.normal[:] for v in m.vertices]); ob.evaluated_get(dg_).to_mesh_clear(); return V, Tr, N
# ---------------- толщина слоя одежды над кожей (исходная стойка): луч по нормали до наружной поверхности ткани
layer = np.zeros(n)
if gar:
    Vg = []; Tg = []; k0 = 0
    for g_ in gar: V_, T_, _ = ev_mesh(g_); Vg.append(V_); Tg.append(T_ + k0); k0 += len(V_)
    bg = BVHTree.FromPolygons(np.vstack(Vg).tolist(), np.vstack(Tg).tolist())
    for i in range(n):
        o_ = Vector(co[i]) + Vector(nrm0[i]) * 0.0003; d_ = Vector(nrm0[i]); far = 0.0; t = 0.0
        for _ in range(4):
            h = bg.ray_cast(o_ + d_ * t, d_, 0.014 - t)
            if h[0] is None: break
            t += h[3] + 1e-5; far = t
        layer[i] = far
print("слой одежды над кожей: покрыто вершин %d, средняя толщина %.1f мм, макс %.1f мм" % ((layer > 0).sum(), layer[layer > 0].mean() * 1e3, layer.max() * 1e3))
HAIR = 0.006                                                # затылок над ковриком: между кожей головы и ковриком лежат волосы
HANDGAP = float(os.environ.get("HANDGAP", 0.0021)); FINGGAP = float(os.environ.get("FINGGAP", 0.0019))                                            # кожа кисти — кожа спины: прижатая ткань (0,4 мм + толщина 1,2 мм) и зазор
FAB = 0.0016                                                # сжатая ткань между кожей и опорой/ладонью (толщина 1,2 мм + зазор)
lay = np.where(layer > 0, FAB, 0.0); lay[B.head] = HAIR
corr = {"head": 0.0, "S": 0.0, "E": 0.0, "palm": 0.0, "fing": 0.0}       # поправки зон по замеру на сглаженных сетках: голова, плечевой пояс под тканью, открытая кожа руки, ладони
COV = layer > 0
def CZ(): return np.where(B.head, corr["head"], np.where((B.w_arm > 0.5) & ~COV, corr["E"], corr["S"]))
# ---------------- руки: множества вершин и оси по сторонам
FNAMES = [k for k in rig.names if k.startswith(("f_", "thumb"))]
class Arm:
    def __init__(self, sd):
        self.sd = sd; self.sx = 1.0 if sd == "L" else -1.0; suf = "." + sd; nm = lambda pre: [k for k in rig.names if k.startswith(pre) and (k.endswith(suf) or (suf + "#") in k)]
        wof = lambda names: W[:, [ix[k] for k in names]].sum(1)
        self.arm = wof(nm(("upper_arm", "forearm", "hand", "f_", "thumb"))) > 0.5; self.hand = wof(nm(("hand", "f_", "thumb"))) > 0.5; self.limb = self.arm & ~self.hand; self.fore = wof(nm(("forearm",))) > 0.5
        self.fdir = rig.tail["f_middle.03" + suf] - rig.B["hand" + suf][1]; self.fdir /= np.linalg.norm(self.fdir); r = J["palm.01%s_tail" % suf] - J["palm.04%s_tail" % suf]; r -= self.fdir * (r @ self.fdir); self.rdir = r / np.linalg.norm(r)
        self.pn = self.sx * np.cross(self.fdir, self.rdir)                                   # ладонная нормаль (куда «смотрит» ладонь)
        self.palm = (W[:, ix["hand" + suf]] > 0.5) & (nrm0 @ self.pn > 0.5); wth = wof(nm(("thumb",))); self.thumb = wth > 0.5
        self.fing = self.hand & (W[:, ix["hand" + suf]] < 0.5) & (nrm0 @ self.pn > 0.5) & (wth < 0.3)
        self.a0 = rig.axis["upper_arm" + suf]; self.f0 = rig.axis["forearm" + suf]; h = np.cross(self.a0, self.f0); self.e_rest = math.asin(np.linalg.norm(h)); self.h0 = h / np.linalg.norm(h)
        self.curl_ax = np.cross(self.fdir, self.pn); self.FING = [k for k in rig.B if k.startswith("f_") and k.endswith(suf)]; td = rig.axis["thumb.01" + suf]; t = np.cross(td, self.rdir); self.th_ax = t / np.linalg.norm(t)
        self.Lu = float(np.linalg.norm(rig.B["forearm" + suf][1] - rig.B["upper_arm" + suf][1])); self.Lf = float(np.linalg.norm(rig.B["hand" + suf][1] - rig.B["forearm" + suf][1]))
        self.pc0 = co[self.palm].mean(0) - rig.B["hand" + suf][1]                             # центр ладони относительно запястья (исходная стойка)
        self.heel = self.palm & ((co - co[self.palm].mean(0)) @ self.fdir < 0)                # основание ладони (половина ладони у запястья)
        self.elb_r = float(np.percentile(np.linalg.norm(co[self.limb] - rig.B["forearm" + suf][1], axis=1)[np.linalg.norm(co[self.limb] - rig.B["forearm" + suf][1], axis=1) < 0.06], 80))
ARMS = {sd: Arm(sd) for sd in "LR"}; AL = ARMS["L"]; armL = AL.arm; palmL = AL.palm; fingL = AL.fing; thumbL = AL.thumb; limbL = AL.limb
print("кисть L: ладонная нормаль", AL.pn.round(2), "; вершин ладони %d/%d, подушечек пальцев %d/%d; плечо %.0f мм, предплечье %.0f мм, радиус локтя ~%.0f мм" % (AL.palm.sum(), ARMS["R"].palm.sum(), AL.fing.sum(), ARMS["R"].fing.sum(), AL.Lu * 1e3, AL.Lf * 1e3, AL.elb_r * 1e3))
# ---------------- этап А: корпус, шея, голова, ключицы
def pose_trunk(x):
    l2, a3, a4, a5, a6, ce, cr = x
    p = {"spine": RX(180 + 90 - TILT), "spine.002": RX(l2), "spine.003": RX(a3), "spine.004": RX(a4), "spine.005": RX(a5), "spine.006": RX(a6)}
    p["shoulder.L"] = RZ(cr) @ RY(-ce); p["shoulder.R"] = mirror(p["shoulder.L"]); p.update(ARMPREV); return p
HAND_POLYS = [q for q in B.polys if all(B.w_hand[v] > 0.5 for v in q)]
OWN_POLYS = [q for q in B.skin_polys if not any(B.w_hand[v] > 0.5 or B.w_fore[v] > 0.5 or B.w_head[v] > 0.5 for v in q)]      # кожа, на которой лежит одежда
ARMPREV = {}; LIMB = (B.w_arm > 0.5) & ~(B.w_hand > 0.5)
lay_poly = np.array([lay[list(p)].mean() for p in B.chest_polys])
def chin_gap(P):
    bv = BVHTree.FromPolygons(P.tolist(), B.chest_polys); dm = 1e9
    for i in np.nonzero(B.chin)[0]:
        l, nr, k, d = bv.find_nearest(Vector(P[i])); dm = min(dm, (Vector(P[i]) - l).dot(nr) - lay_poly[k])
    return dm
def measA(x):
    T = rig.fk(pose_trunk(x)); P = rig.skin(co, W, T); zo = P[:, 2] - lay - CZ()
    zh = zo[B.head].min(); zb = min(zo[B.back].min(), zo[LIMB & COV].min() if ARMPREV else 9.0); zn = zo[B.neck].min()
    face = T[2]["spine.006"][0] @ np.array([0, -1.0, 0]); return zh - zb, zn - zb, chin_gap(P), math.degrees(math.atan2(face[1], face[2])), P, T
L2T = float(E("L2T", 2.0)); L2MAX = float(E("L2MAX", 6.0)); A3T = float(E("A3T", 15.0)); A3MAX = float(E("A3MAX", 28.0)); F0 = float(E("FACE", -10.0)); A4T = float(E("A4T", 32.0)); A4MAX = float(E("A4MAX", 40.0)); A5 = float(E("A5", 20.0)); A6 = float(E("A6", 14.0)); WD = float(E("WDIST", 0.10))
CET = float(E("CET", 30.0)); CEMAX = float(E("CEMAX", 42.0))
def solveA():
    def res(x):
        d, dn, g, fa, _, _ = measA(x); l2, a3, a4, a5, a6, ce, cr = x
        return [d / 0.001, min(dn, 0.0) / 0.0005, (g - 0.0015) / 0.001, (fa - F0) / 4.0, 0.05 * (l2 - L2T), 0.05 * (a3 - A3T), WD * (a4 - A4T), WD * (a5 - A5), WD * (a6 - A6), 0.04 * (ce - CET), 0.04 * (cr - 14)]
    lo_ = [-5, -5, 10, 0, 0, 0, 0]; hi_ = [L2MAX, A3MAX, A4MAX, 35, 35, CEMAX, 26]; x0 = np.clip([2, 14, 34, 18, 12, 32, 16], np.array(lo_) + 1e-3, np.array(hi_) - 1e-3)
    r = least_squares(res, x0, bounds=(lo_, hi_), diff_step=1e-3); return r.x
# ---------------- этап Б: ноги вертикально, носки вытянуты
def pose_legs(p, G):
    Rg = G["spine"][0]; hip = rig.B["thigh.L"][1]; ank = rig.B["foot.L"][1]; v = Rg @ (ank - hip); h = math.degrees(math.atan2(v[1], v[2])) + float(E("LEGLEAN", 0.0))      # отклонение линии «тазобедренный — голеностоп» от вертикали (в сагиттальной плоскости)
    for sd in "LR": p["thigh." + sd] = RX(h); p["shin." + sd] = RX(float(E("KNEE", 0.0))); p["foot." + sd] = RX(float(E("ANKLE", 48.0))); p["toe." + sd] = RX(float(E("TOE", 18.0)))
    return h
# ---------------- этап В: руки — аналитическая постановка (ладонь на спине, локоть на коврике), затем доводка по сетке
def arm_bones(A, p, G, Gu, e, Gh, curl, thumb):
    """Глобальные повороты плеча и кисти + сгиб локтя → локальные повороты костей руки в p."""
    suf = "." + A.sd; Rp = G["shoulder" + suf][0]; hinge = rot(A.h0, e); Q = (Gu @ hinge).T @ Gh; sw, th = PF.swing_twist(Q.T, A.f0); pron = -th; wrist = sw.T
    p["upper_arm" + suf] = Rp.T @ Gu; p["forearm" + suf] = hinge @ rot(A.f0, pron); p["hand" + suf] = wrist
    for k in A.FING: p[k] = rot(A.curl_ax, curl * (0.6 if ".01." in k else 1.0))
    p["thumb.01" + suf] = rot(A.th_ax, thumb); return pron, wrist
def solve_arm(A, p, G0, Pt):
    suf = "." + A.sd; sx = A.sx; bvt = BVHTree.FromPolygons(Pt.tolist(), B.trunk_polys); TP = B.trunk_polys; lay_tp = np.array([lay[list(q)].mean() for q in TP]); cen0 = np.array([co[list(q)].mean(0) for q in TP]); nr0 = np.array([nrm0[list(q)].mean(0) for q in TP])
    Rt = G0["spine.001"][0]; t_up = Rt @ np.array([0, 0, -1.0]); inw = np.array([-sx, 0, 0]); S_ = rig.joint(G0, "upper_arm" + suf)
    H0 = np.stack([A.fdir, A.rdir, A.pn], 1); F0_ = np.stack([A.a0, A.h0, np.cross(A.a0, A.h0)], 1); EX = float(E("ELBX", -0.02)); GAP = 0.001; best = None
    def analytic(zlev, xlat, he):
        k = int(np.argmin(np.where((nr0[:, 1] > 0.5) & (cen0[:, 0] * sx > 0), np.abs(cen0[:, 0] * sx - xlat) + np.abs(cen0[:, 2] - zlev), 9.0))); q = list(TP[k]); ps = Pt[q].mean(0)
        ns = np.cross(Pt[q[1]] - Pt[q[0]], Pt[q[2]] - Pt[q[0]]) if len(q) == 3 else np.cross(Pt[q[2]] - Pt[q[0]], Pt[q[3]] - Pt[q[1]]); ns /= np.linalg.norm(ns)
        pt = -ns; ft = t_up * math.cos(math.radians(FANG)) + inw * math.sin(math.radians(FANG)); ft -= pt * (ft @ pt); ft /= np.linalg.norm(ft); rt = sx * np.cross(pt, ft); Gh = np.stack([ft, rt, pt], 1) @ H0.T
        Wj = ps + ns * (lay_tp[k] + corr["palm"] + GAP + PALM_H) - Gh @ A.pc0; D = float(np.linalg.norm(Wj - S_))
        if D > A.Lu + A.Lf - 1e-4 or D < abs(A.Lu - A.Lf) + 1e-4: return None
        dh = (Wj - S_) / D; a_ = (A.Lu ** 2 - A.Lf ** 2 + D * D) / (2 * D); r_ = math.sqrt(max(A.Lu ** 2 - a_ * a_, 0.0)); u = np.cross(dh, [0, 0, 1.0]); u /= np.linalg.norm(u); v = np.cross(dh, u); c0 = S_ + a_ * dh
        z0 = ZM + he; A_, B_, C_ = r_ * u[2], r_ * v[2], z0 - c0[2]; R_ = math.hypot(A_, B_)                                # r(cosθ·u_z + sinθ·v_z) = z0 − c_z
        if R_ < 1e-9 or abs(C_ / R_) > 1: return None
        ph = math.atan2(B_, A_); sols = [ph + math.acos(C_ / R_), ph - math.acos(C_ / R_)]; Es = [c0 + r_ * (math.cos(t) * u + math.sin(t) * v) for t in sols]; Ej = max(Es, key=lambda q_: q_[0] * sx)      # локоть снаружи
        ua = (Ej - S_) / A.Lu; fa = (Wj - Ej) / A.Lf; h = np.cross(ua, fa); e = math.atan2(np.linalg.norm(h), float(ua @ fa)) - A.e_rest; h /= np.linalg.norm(h)
        Gu = np.stack([ua, h, np.cross(ua, h)], 1) @ F0_.T; return dict(Gu=Gu, Gh=Gh, e=e, E=Ej, W=Wj, zlev=zlev, ft=ft, ns=ns)
    cand = []
    for zlev in np.arange(1.14, 1.36, 0.01):
        an = analytic(zlev, XLAT, A.elb_r + 0.001)
        if an is None: continue
        q = dict(p); pron, wrist = arm_bones(A, q, G0, an["Gu"], an["e"], an["Gh"], 0.05, math.radians(25)); wang = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(wrist) - 1) / 2))))
        cost = abs(an["E"][0] * sx - (S_[0] * sx + EX)) / 0.03 + max(wang - 60, 0) / 10 + max(abs(math.degrees(pron)) - 80, 0) / 10 + abs(zlev - ZPREF) / 0.10; cand.append((cost, zlev, an, wang, math.degrees(pron)))
    if not cand: raise RuntimeError("рука %s: ладонь не достаёт до спины при локте на коврике" % A.sd)
    cand.sort(key=lambda t: t[0]); cost, zlev, an, wang, prn = cand[0]
    print("   рука %s, постановка: ладонь на уровне %.2f (исх. высота), локоть (%+.0f, %+.0f, %.0f) при плечевом суставе (%+.0f, %+.0f, %.0f), сгиб локтя %.0f°, запястье %.0f°, пронация %+.0f°; вариантов %d" % (A.sd, zlev, *(an["E"] * 1e3), *(S_ * 1e3), math.degrees(an["e"] + A.e_rest), wang, prn, len(cand)))
    # --- доводка по сетке: малые поправки поворотов
    sel = np.nonzero(A.arm)[0]; Wa = W[sel]; ca = co[sel]; li = A.limb[sel]; laya = (lay + CZ())[sel]; pidx = np.nonzero(A.palm[sel])[0]; u_ = (ca[pidx] - ca[pidx].mean(0)) @ A.fdir; v_ = (ca[pidx] - ca[pidx].mean(0)) @ A.rdir
    quad = [pidx[(u_ >= 0) & (v_ >= 0)], pidx[(u_ >= 0) & (v_ < 0)], pidx[(u_ < 0) & (v_ >= 0)], pidx[(u_ < 0) & (v_ < 0)]]; fidx = np.nonzero(A.fing[sel])[0]; tidx = np.nonzero(A.thumb[sel])[0]; lidx = np.nonzero(A.fore[sel])[0][::2]
    def sdist(Pp):
        out = np.zeros(len(Pp))
        for k, q in enumerate(Pp): l, nr, pi, d = bvt.find_nearest(Vector(q)); out[k] = (Vector(q) - l).dot(nr) - lay_tp[pi] - corr["palm"]
        return out
    neg = lambda d, g, sc: float(np.sqrt((np.maximum(g - d, 0.0) ** 2).sum())) / sc
    smin = lambda z: (lambda m: -math.log(float(np.exp(-(z - m) * 1500.0).sum())) / 1500.0 + m)(float(z.min()))
    def run(y, full=False):
        q = dict(p); pron, wrist = arm_bones(A, q, G0, rotvec(y[0:3]) @ an["Gu"], an["e"] + y[3], rotvec(y[4:7]) @ an["Gh"], y[7], y[8]); T = rig.fk(q, TROOT); Pa = rig.skin(ca, Wa, T); G = T[2]
        zl = Pa[li, 2] - laya[li] - ZM; Ej = rig.joint(G, "forearm" + suf); Sj = rig.joint(G, "upper_arm" + suf); ne = np.linalg.norm(Pa - Ej, axis=1) < 0.075; ze = zl[ne[li]]; far = np.linalg.norm(Pa[li] - Sj, axis=1) > 0.11
        dq = [sdist(Pa[qq]) for qq in quad]; dpal = np.array([smin(d) for d in dq]); dall = np.concatenate(dq); df = sdist(Pa[fidx]) - corr["fing"]; dt_ = sdist(Pa[tidx]) - corr["fing"]; dl = sdist(Pa[lidx])
        wang = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(wrist) - 1) / 2))))
        r = [neg(zl[far], 0.0003, 0.0005), (smin(ze) - 0.0008) / 0.0007] + list((dpal[2:] - GAP) / 0.0007) + list((dpal[:2] - GAP - 0.001) / 0.004) + [neg(np.concatenate([dall, df]), GAP + 0.0004, 0.0004), (smin(df) - GAP - 0.0008) / 0.003, neg(dt_, GAP * 0.5, 0.0007), (np.percentile(dt_, 20) - 0.003) / 0.008, neg(dl, 0.004, 0.002)]
        r += [max(wang - 65.0, 0.0) / 4.0, max(abs(math.degrees(pron)) - 85.0, 0.0) / 4.0] + list(0.25 * np.asarray(y[:7]) / 0.1) + [0.08 * (y[7] - 0.15) / 0.2, 0.2 * (y[8] - math.radians(25)) / 0.3]
        if full: return dict(zmin=float(zl[far].min()), zelb=float(ze.min()), Ej=Ej, dpal=np.array([d.min() for d in dq]), dpmin=float(dall.min()), df=df, dt=dt_, dl=dl, wang=wang, pron=math.degrees(pron), e=math.degrees(an["e"] + y[3] + A.e_rest), q=q, res=np.array(r), zlev=zlev)
        return r
    lo = np.r_[[-0.3] * 3, -0.35, [-0.5] * 3, -0.15, 0.0]; hi = np.r_[[0.3] * 3, 0.35, [0.5] * 3, math.radians(50), math.radians(50)]; y00 = np.r_[np.zeros(7), 0.15, math.radians(25)]; Gh0 = an["Gh"]
    starts = [y00] + [np.r_[np.zeros(4), (Gh0 @ ax_) * ang, 0.0, math.radians(25)] for ax_, ang in ((A.rdir, 0.18), (A.rdir, -0.18), (A.fdir, 0.15), (A.fdir, -0.15))]
    for y in starts:
        rr = least_squares(run, np.clip(y, lo + 1e-6, hi - 1e-6), bounds=(lo, hi), diff_step=2e-3, max_nfev=90, xtol=1e-9, ftol=1e-9, x_scale=0.1)
        if best is None or rr.cost < best.cost: best = rr
    for st in (1e-3, 4e-4):
        rr = least_squares(run, best.x, bounds=(lo, hi), diff_step=st, max_nfev=150, xtol=1e-10, ftol=1e-10, x_scale=0.1)
        if rr.cost < best.cost: best = rr
    d = run(best.x, True); d["y"] = best.x
    print("   рука %s, доводка (cost %.2f): низ руки %+.1f мм, локоть %+.1f мм над ковриком; ладонь−спина по четвертям %s мм (мин %+.1f); пальцы мин %+.1f, большой мин %+.1f, предплечье–корпус мин %+.1f мм; локоть %.0f°, запястье %.0f°, пронация %+.0f°, пальцы %.0f°, большой %.0f°; поправки поворотов до %.1f°" % (
        A.sd, best.cost, d["zmin"] * 1e3, d["zelb"] * 1e3, (d["dpal"] * 1e3).round(1), d["dpmin"] * 1e3, d["df"].min() * 1e3, d["dt"].min() * 1e3, d["dl"].min() * 1e3, d["e"], d["wang"], d["pron"], math.degrees(best.x[7]), math.degrees(best.x[8]), np.degrees(np.abs(best.x[:7]).max())))
    return d
PALM_H = float(E("PALMH", 0.012)); FANG = float(E("FANG", 20.0)); XLAT = float(E("PALMX", 0.085)); ZPREF = float(E("PALMZ", 1.26))
# ---------------- сборка позы
def build():
    global TROOT, ARMPREV
    xA = solveA(); d, dn, g, fa, P, T = measA(xA); p = pose_trunk(xA); h = pose_legs(p, T[2])
    zo = P[:, 2] - lay - CZ(); low = min(zo[B.head].min(), zo[B.trunk].min(), zo[LIMB & COV].min() if ARMPREV else 9.0); sh = 0.5 * (rig.joint(T[2], "upper_arm.L") + rig.joint(T[2], "upper_arm.R"))
    TROOT = np.array([-sh[0], float(E("SHY", 0.12)) - sh[1], ZM + 0.0005 - low]); pt_ = {k: v for k, v in p.items() if not k.startswith(("upper_arm", "forearm", "hand", "f_", "thumb"))}; T = rig.fk(pt_, TROOT); P = rig.skin(co, W, T); arms = {}
    ptr = dict(pt_)
    for inner in range(2):
        pt_ = dict(ptr); T = rig.fk(pt_, TROOT); P = rig.skin(co, W, T)
        for sd in "LR": arms[sd] = solve_arm(ARMS[sd], pt_, T[2], P); pt_ = arms[sd]["q"]
        p = pt_; T = rig.fk(p, TROOT); P = rig.skin(co, W, T)
        zo = P[:, 2] - lay - CZ(); low = min(zo[B.head].min(), zo[B.trunk].min(), zo[LIMB & COV].min()); dz = ZM + 0.0005 - low; TROOT = TROOT + [0, 0, dz]; T = rig.fk(p, TROOT); P = rig.skin(co, W, T)
        if abs(dz) < 0.0004: break
    ARMPREV = {k: v for k, v in p.items() if k.startswith(("upper_arm", "forearm", "hand", "f_", "thumb"))}
    return dict(xA=xA, hip=h, arms=arms, p=p, T=T, P=P, A=(d, dn, g, fa))
# ---------------- запись в сцену: тело, одежда, брови
P_rest_g = {g_.name: np.array([v.co[:] for v in g_.data.vertices]) for g_ in gar}; Wg = {k: rig.transfer(v) for k, v in P_rest_g.items()}; bv_rest = BVHTree.FromPolygons(co.tolist(), B.skin_polys)
d0g = {}
for k, Pg in P_rest_g.items():
    d0 = np.zeros(len(Pg))
    for i, q in enumerate(Pg): l, nr, _, _ = bv_rest.find_nearest(Vector(q)); d0[i] = (Vector(q) - l).dot(nr)
    d0g[k] = d0
TIGHT = {k: (v[:, 2] > J["spine.003_tail"][2] - 0.045) & (np.hypot(v[:, 0], v[:, 1] - J["spine.003_tail"][1]) < 0.11) for k, v in P_rest_g.items()}      # воротник у основания шеи — вплотную
brow0 = bpy.data.objects["brows"].matrix_world.copy() if "brows" in bpy.data.objects else None
def apply(P, T, troot):
    Rs, ts, G = T; Tt = T; Pb = P.copy()
    for v, c in zip(o.data.vertices, Pb): v.co = c
    o.data.update(); bv1 = BVHTree.FromPolygons(Pb.tolist(), OWN_POLYS); fixed = {}; bv_hand = BVHTree.FromPolygons(Pb.tolist(), HAND_POLYS); kd_hand = cKDTree(Pb[B.w_hand > 0.5])
    for g_ in gar:
        Pg = rig.skin(P_rest_g[g_.name], Wg[g_.name], Tt); d0 = d0g[g_.name]; nf = 0
        for it in range(3):
            for i in range(len(Pg)):
                l, nr, _, _ = bv1.find_nearest(Vector(Pg[i])); d1 = (Vector(Pg[i]) - l).dot(nr); tg = max(d0[i], 0.0015) if not TIGHT[g_.name][i] else 0.0015
                if d1 < tg - 1e-5 or d1 > tg + 0.003: Pg[i] = np.array(l + nr * (tg if d1 < tg else tg + 0.003)); nf += it == 0
        nsq = 0; nmat = 0
        for i in range(len(Pg)):                              # ткань под кистью и вокруг неё прижата к коже (в 8 мм от кисти — вплотную, к 30 мм — обычный отступ)
            dh_, ih_ = kd_hand.query(Pg[i])
            if dh_ > 0.045: continue
            l, nr, _, _ = bv1.find_nearest(Vector(Pg[i])); d1 = (Vector(Pg[i]) - l).dot(nr); lh, nh, _, dd = bv_hand.find_nearest(Vector(np.array(l))); t_ = min(max((dd - 0.015) / 0.02, 0.0), 1.0); tg = 0.0002 + t_ * t_ * (3 - 2 * t_) * max(d1 - 0.0002, 0.0)
            if tg < d1: Pg[i] = np.array(l + nr * tg); nsq += 1
        low = Pg[:, 2] < ZM + 0.0014; nmat = int(low.sum()); Pg[low, 2] = ZM + 0.0014                      # ткань под опорой лежит на коврике (наружная сторона — на 1,2 мм ниже базовой)
        for v, c in zip(g_.data.vertices, Pg): v.co = c
        g_.data.update(); fixed[g_.name] = (nf, nsq, nmat)
    ih = ix["spine.006"]; M = Matrix.Identity(4)
    for r_ in range(3):
        for c_ in range(3): M[r_][c_] = Rs[ih][r_, c_]
        M[r_][3] = ts[ih][r_]
    if brow0 is not None: bpy.data.objects["brows"].matrix_world = M @ brow0
    return Pb, Tt, fixed, (Rs[ih], ts[ih])
# ---------------- замеры на вычисленных сетках
kd_rest = cKDTree(co)
def _mask(on):
    for m_ in o.modifiers:
        if m_.type == 'MASK': m_.show_viewport = on
_mask(False); VS_REST = ev_mesh(o)[0]; NN_FULL = kd_rest.query(VS_REST)[1]; _mask(True); NN_MASK = kd_rest.query(ev_mesh(o)[0])[1]; NN_GAR = {g_.name: kd_rest.query(ev_mesh(g_)[0])[1] for g_ in gar}
def zones():
    """Зазоры до коврика по зонам на вычисленных сетках, м: кожа (вся, включая скрытую под одеждой) и наружная поверхность ткани."""
    out = {}; _mask(False); Vs, Ts, Ns = ev_mesh(o); _mask(True); nn = NN_FULL; zs = Vs[:, 2] - ZM; mn = lambda z, m: float(z[m].min()) if m.any() else float("nan"); cov = (layer > 0)[nn]
    out["голова (кожа)"] = mn(zs, B.head[nn]); out["шея (кожа)"] = mn(zs, B.neck[nn]); out["плечи/спина (кожа, вся)"] = mn(zs, B.back[nn])
    for sd in "LR": A = ARMS[sd]; out["плечо %s под рукавом (кожа)" % sd] = mn(zs, A.limb[nn] & cov); out["рука %s (кожа)" % sd] = mn(zs, A.limb[nn] & ~cov); out["локоть %s (кожа)" % sd] = mn(zs, A.limb[nn] & ~cov)
    out["кисти"] = mn(zs, (B.w_hand > 0.5)[nn])
    for g_ in gar: Vg_, Tg_, _ = ev_mesh(g_); out["ткань: %s" % g_.name] = float((Vg_[:, 2] - ZM).min())
    return out
def palm_gap():
    """Кисти и предплечья относительно кожи спины (вычисленные сетки): минимальный зазор и нижний квартиль, мм. Под ладонью — сжатая ткань 1,2 мм."""
    _mask(False); Vs, Ts, Ns = ev_mesh(o); _mask(True); nn = NN_FULL
    keep = (~(B.w_arm[nn] > 0.5))[Ts].all(1); Tk = Ts[keep]; bv = BVHTree.FromPolygons(Vs.tolist(), Tk.tolist()); res = {}; AR = ARMS["R"]
    Vt_, Tt_, _ = ev_mesh(bpy.data.objects["top"]); bvt_ = BVHTree.FromPolygons(Vt_.tolist(), Tt_.tolist())
    for nm, m in (("ладонь L", AL.palm), ("ладонь R", AR.palm), ("основание ладони L", AL.heel), ("основание ладони R", AR.heel), ("пальцы L", AL.fing), ("пальцы R", AR.fing), ("большой палец L", AL.thumb), ("большой палец R", AR.thumb), ("предплечье L", AL.fore), ("предплечье R", AR.fore)):
        ds = []; dt = []
        for q in Vs[m[nn]]:
            l, nr, ti, d = bv.find_nearest(Vector(q)); ds.append((Vector(q) - l).dot(nr)); h_ = bvt_.find_nearest(Vector(q), 0.05)
            if h_[0] is not None: dt.append((Vector(q) - h_[0]).length * (1 if (Vector(q) - h_[0]).dot(h_[1]) >= 0 else -1))
        ds = np.array(ds); res[nm] = (ds.min() * 1e3, np.percentile(ds, 25) * 1e3); res[nm + " (до ткани)"] = (min(dt) * 1e3 if dt else float("nan"), np.percentile(dt, 25) * 1e3 if dt else float("nan"))
    # ткань внутри кисти: вершины вычисленной сетки одежды рядом с кистью, лежащие под её поверхностью
    hm = (B.w_hand > 0.5)[nn]; am = ((B.w_hand > 0.5) | (B.w_fore > 0.5))[nn]; Th = Ts[am[Ts].all(1)]; bvh_ = BVHTree.FromPolygons(Vs.tolist(), Th.tolist()); kdh = cKDTree(Vs[hm]); inside = 0
    for g_ in gar:
        Vg_, _, _ = ev_mesh(g_); near = np.nonzero(kdh.query(Vg_)[0] < 0.012)[0]
        for i in near:
            l, nr, _, d = bvh_.find_nearest(Vector(Vg_[i])); inside += (Vector(Vg_[i]) - l).dot(nr) < -0.0003
    res["ткань внутри кистей, точек"] = (float(inside), float(inside))
    return res
# ---------------- два прохода: решение → запись → замер на сглаженных сетках → поправки зон
for ps in range(int(E("PASSES", 3))):
    R = build(); troot = TROOT; Pb, Tt, fixed, head_T = apply(R["P"], R["T"], troot); zn_ = zones(); pg = palm_gap()
    print("ПРОХОД %d (%.0f с). шея/корпус: Т12 %+.1f°, Т8 %+.1f°, шейно-грудной %.1f°, шейный %.1f°, голова %.1f°, ключицы: подъём %.1f°, назад %.1f°; тазобедренные %+.1f°; лицо %+.1f° от вертикали" % (ps, time.time() - T0, *R["xA"], R["hip"], R["A"][3]))
    print("   зазоры до коврика, мм: " + "; ".join("%s %+.2f" % (k, v * 1e3) for k, v in zn_.items())); print("   кисти, мм (мин., нижний квартиль): " + "; ".join("%s %+.2f / %+.2f" % (k, *v) for k, v in pg.items() if "до ткани" not in k and "ткань" not in k))
    if ps == int(E("PASSES", 3)) - 1: break
    k_ = 0.8; gS = np.nanmin([zn_["плечи/спина (кожа, вся)"], zn_["шея (кожа)"], zn_["плечо L под рукавом (кожа)"], zn_["плечо R под рукавом (кожа)"]]); gE = np.nanmin([zn_["рука L (кожа)"], zn_["рука R (кожа)"]])
    hm_ = min(pg[k][0] for k in ("основание ладони L", "основание ладони R")) * 1e-3; hf_ = min(pg[k][0] for k in ("пальцы L", "пальцы R", "большой палец L", "большой палец R")) * 1e-3      # основание ладони и пальцы (кожа–кожа)
    corr["fing"] -= k_ * ((hf_ - FINGGAP) - (hm_ - HANDGAP))
    corr["head"] -= k_ * (zn_["голова (кожа)"] - HAIR); corr["S"] -= k_ * (gS - FAB - 0.0003); corr["E"] -= k_ * (gE - 0.0006); corr["palm"] -= k_ * (hm_ - HANDGAP)
    print("   поправки зон, мм:", {k: round(float(v) * 1e3, 2) for k, v in corr.items()})

# ================= после решения: общий сдвиг до касания, коврик, волосы, контроль, запись =================
Rs_, ts_, G_ = Tt
def lowest():
    zn = zones(); return min(v for k, v in zn.items() if k not in ("кисти",) and v == v), zn
low_, zn_ = lowest()
if low_ < 0.0002:                                           # ничего не ниже поверхности коврика
    dz = 0.0003 - low_
    for ob_ in [o] + gar:
        for v in ob_.data.vertices: v.co.z += dz
        ob_.data.update()
    Pb = Pb + [0, 0, dz]; head_T = (head_T[0], head_T[1] + [0, 0, dz]); TROOT = TROOT + [0, 0, dz]
    if brow0 is not None: bpy.data.objects["brows"].matrix_world.translation.z += dz
    print("общий подъём фигуры на %.2f мм (до касания без заглубления)" % (dz * 1e3)); low_, zn_ = lowest()
G_ = rig.fk(R["p"], TROOT)[2]
# ---- коврик и пол
def box(name, sx, sy, z0, z1, col, rough):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); me_ = bpy.data.meshes.new(name); bm.to_mesh(me_); bm.free(); ob_ = bpy.data.objects.new(name, me_); bpy.context.scene.collection.objects.link(ob_)
    ob_.scale = (sx, sy, z1 - z0); ob_.location = (0, 0, 0.5 * (z0 + z1)); m_ = bpy.data.materials.new("ny_" + name); m_.use_nodes = True; b_ = m_.node_tree.nodes["Principled BSDF"]; b_.inputs["Base Color"].default_value = (*[(c / 255) ** 2.2 for c in col], 1); b_.inputs["Roughness"].default_value = rough; me_.materials.append(m_); return ob_
for nm_ in ("yoga_mat", "floor"):
    if nm_ in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm_])
mat_o = box("yoga_mat", MAT_W, MAT_L, 0.0, ZM, (92, 96, 104), 0.85); bv_ = mat_o.modifiers.new("bev", "BEVEL"); bv_.width = 0.002; bv_.segments = 2
floor_o = box("floor", 8.0, 8.0, -0.02, 0.0, (214, 212, 208), 0.6)
MATBOX = (-MAT_W / 2, MAT_W / 2, -MAT_L / 2, MAT_L / 2)
zplane = lambda x, y: np.where((x > MATBOX[0]) & (x < MATBOX[1]) & (y > MATBOX[2]) & (y < MATBOX[3]), ZM, 0.0)
# ---- одежда: доводка по сглаженным сеткам (ткань не под видимой кожей, кожа не сквозь ткань, ткань не внутри кистей)
def repair():
    out = {}
    for g_ in gar:
        Pg = np.array([v.co[:] for v in g_.data.vertices]); kdg = cKDTree(Pg); nrep = 0
        for it in range(4):
            _mask(True); Vv_, Tv_, Nv_ = ev_mesh(o); own_ = ~((B.w_hand > 0.5) | (B.w_fore > 0.5) | (B.w_head > 0.5))[NN_MASK]; bvo = BVHTree.FromPolygons(Vv_.tolist(), Tv_[own_[Tv_].all(1)].tolist())
            _mask(False); Vf_, Tf_, _ = ev_mesh(o); _mask(True); am_ = ((B.w_hand > 0.5) | (B.w_fore > 0.5))[NN_FULL]; bvh_ = BVHTree.FromPolygons(Vf_.tolist(), Tf_[am_[Tf_].all(1)].tolist()); kdh_ = cKDTree(Vf_[(B.w_hand > 0.5)[NN_FULL]])
            Vg_, Tg_, Ng_ = ev_mesh(g_); push = {}; pull = set()
            for k_, p_ in enumerate(Vg_):
                q = Vector(p_); r_ = bvo.find_nearest(q, 0.012)
                if r_[0] is not None and (q - r_[0]).dot(r_[1]) < -0.0002:
                    for bi in kdg.query(p_, k=3)[1]: push[bi] = max(push.get(bi, 0.0), -(q - r_[0]).dot(r_[1]) + 0.0006)
                if kdh_.query(p_)[0] < 0.012:
                    h_ = bvh_.find_nearest(q)
                    if h_[0] is not None and (q - h_[0]).dot(h_[1]) < -0.0002: pull.update(kdg.query(p_, k=3)[1].tolist())
            bg_ = BVHTree.FromPolygons(Vg_.tolist(), Tg_.tolist())
            for p_, nr_ in zip(Vv_[own_], Nv_[own_]):                  # видимая кожа сквозь ткань: ткань рядом — наружу
                r_ = bg_.find_nearest(Vector(p_), 0.02)
                if r_[0] is None: continue
                dv = np.array(r_[0]) - p_; sd_ = float(dv @ nr_); tang = np.linalg.norm(dv - sd_ * nr_)
                if tang <= 0.002 + 0.15 * abs(sd_) and sd_ < 0:
                    for bi in kdg.query(r_[0][:], k=3)[1]: push[bi] = max(push.get(bi, 0.0), -sd_ + 0.0008)
            if not push and not pull: break
            bvs = BVHTree.FromPolygons(np.array([v.co[:] for v in o.data.vertices]).tolist(), OWN_POLYS)
            for bi, dd in push.items():
                l_, n_, _, _ = bvs.find_nearest(Vector(Pg[bi])); Pg[bi] = Pg[bi] + np.array(n_) * dd
            for bi in pull:
                l_, n_, _, _ = bvs.find_nearest(Vector(Pg[bi])); Pg[bi] = np.array(l_ + n_ * 0.0002)
            Pg[:, 2] = np.maximum(Pg[:, 2], ZM + 0.0014)                       # ткань не уходит в коврик
            for v, c in zip(g_.data.vertices, Pg): v.co = c
            g_.data.update(); nrep += len(push) + len(pull)
        out[g_.name] = nrep
    return out
print("ДОВОДКА ОДЕЖДЫ: поправлено вершин", repair())
# ---- волосы: «корни — свободная длина» по силе тяжести
hinfo = None
if "hair" in bpy.data.objects and not E("NOHAIR"):
    ho = bpy.data.objects["hair"]; hm_ = ho.data; Gd = PH.read_grid(hm_); hv = np.array([v.co[:] for v in hm_.vertices]); V0 = hv[Gd]
    ZEYE = float(co[np.unique([v for q, m in zip(B.polys, B.pmat) if m <= 2 for v in q])][:, 2].mean()); head_polys = [q for q in B.skin_polys if all(B.w_head[v] > 0.3 for v in q)]
    bv_head0 = BVHTree.FromPolygons(co.tolist(), head_polys); bv_pose = BVHTree.FromPolygons(Pb.tolist(), B.skin_polys); offs = np.array([0.002 + (min(layer[list(q)].mean(), 0.006) if COV[list(q)].mean() > 0.5 else 0.0) for q in B.skin_polys])
    # волосистая часть головы: не лицо (внутри овала лица по разметке), не ухо, выше линии роста на шее/висках
    P478 = np.load(S + "reom/P478.npy") + [0, 0, HSHIFT[2]]; OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
    from matplotlib.path import Path as _Path
    oval = _Path(P478[OVAL][:, [0, 2]]); Y_EAR = float(P478[[234, 454], 1].mean()); ear_w = np.zeros(n)
    for _k, (_vi, _ww) in RL.weights().items():
        if _k.startswith("DEF-ear"): np.add.at(ear_w, _vi, _ww)
    kd_head = cKDTree(co[B.head]); hidx = np.nonzero(B.head)[0]
    def scalp_fn(s_):
        if s_[1] < Y_EAR + 0.008 and oval.contains_point((s_[0], s_[2])): return False          # лицо
        if ear_w[hidx[kd_head.query(s_)[1]]] > 0.3: return False                              # ухо
        if s_[1] < Y_EAR + 0.012: return s_[2] > ZEYE - 0.015                                # перед ухом: висок и бакенбард выше мочки
        return s_[2] > ZEYE - 0.075                                                           # за ухом и сзади: до линии роста на шее
    img_ = [nd.image for nd in hm_.materials[0].node_tree.nodes if nd.type == 'TEX_IMAGE' and nd.image and nd.image.name.startswith("hair_tex.png")][0]
    opq, ATEX = PH.alpha_grid(hm_, img_)
    if not E("NOFILL"):
        from scipy import ndimage as ndi
        TWi, THi = img_.size; PX = np.array(img_.pixels[:], np.float32).reshape(THi, TWi, 4); NRh = PH.NR; NTh = PH.NT
        # волосистая часть в исходной форме: точка оболочки ближе 30 мм к коже головы и над волосистой частью; ряды от макушки до первой точки вне её
        scg = np.zeros((PH.NZ, NTh), bool)
        for i_ in range(PH.NZ):
            for j_ in range(NTh):
                l_, n_, _, _ = bv_head0.find_nearest(Vector(V0[i_, j_])); scg[i_, j_] = (Vector(V0[i_, j_]) - l_).dot(n_) < 0.03 and scalp_fn(np.array(l_))
        rend = np.array([int(np.argmin(scg[:, j_])) if not scg[:, j_].all() else PH.NZ for j_ in range(NTh)]); rend = ndi.median_filter(rend, size=7, mode="wrap") - 2
        vv = (np.arange(THi) + 0.5) / THi; rowpix = (1 - vv) * (NRh - 1); colpix = (np.arange(TWi) + 0.5) / TWi * NTh
        inside = rowpix[:, None] < np.interp(colpix, np.arange(NTh), rend, period=NTh)[None, :]
        hole = inside & (PX[..., 3] < 0.5); nh = int(hole.sum())
        if nh:
            ok = PX[..., 3] >= 0.5; col = PX[..., :3].copy(); wsum_ = ok.astype(np.float32)
            acc_ = ndi.gaussian_filter(col * wsum_[..., None], (6, 6, 0), mode=("nearest", "wrap", "nearest")); ww_ = ndi.gaussian_filter(wsum_, 6, mode=("nearest", "wrap"))
            for _ in range(6):
                fill = acc_ / np.maximum(ww_[..., None], 1e-4); m_ = hole & (ww_ > 1e-3); col[m_] = fill[m_]
                if (hole & (ww_ <= 1e-3)).sum() == 0: break
                acc_ = ndi.gaussian_filter(acc_, (12, 12, 0), mode=("nearest", "wrap", "nearest")); ww_ = ndi.gaussian_filter(ww_, 12, mode=("nearest", "wrap"))
            PX[hole, :3] = col[hole]; PX[hole, 3] = 1.0; img_.pixels.foreach_set(PX.ravel()); img_.pack()
            opq, ATEX = PH.alpha_grid(hm_, img_)
        # кончики прядей надо лбом и висками (за линией роста): край прозрачности мягкий, без рваных ступенек
        rows_ = (1 - (np.arange(THi) + 0.5) / THi) * (NRh - 1); beyond = rows_[:, None] >= np.interp(colpix, np.arange(NTh), rend + 2, period=NTh)[None, :]
        fr_ = np.array([oval.contains_point((V0[min(int(rend[j_]) + 4, PH.NZ - 1), j_, 0], V0[min(int(rend[j_]) + 4, PH.NZ - 1), j_, 2])) and V0[min(int(rend[j_]) + 4, PH.NZ - 1), j_, 1] < Y_EAR for j_ in range(NTh)])
        fcol = np.interp(colpix, np.arange(NTh), fr_.astype(float), period=NTh)[None, :] > 0.5; zone = beyond & fcol
        al = PX[..., 3].copy(); als = ndi.gaussian_filter(al, (5, 5), mode=("nearest", "wrap")); al = np.where(zone, np.minimum(al, np.clip((als - 0.25) / 0.5, 0, 1)), al); PX[..., 3] = al; img_.pixels.foreach_set(PX.ravel()); img_.pack(); opq, ATEX = PH.alpha_grid(hm_, img_)
        print("ТЕКСТУРА ВОЛОС: смягчён край прядей за линией роста на лбу и висках: %d пикселей" % int(zone.sum()))
        print("ТЕКСТУРА ВОЛОС: дыр в непрозрачности над волосистой частью (у макушки) заполнено %d пикселей (%.2f %% текстуры)" % (nh, 100.0 * nh / (TWi * THi)))
    Vh, hinfo = PH.settle2(V0, head_T[0], head_T[1], scalp_fn, bv_head0, bv_pose, offs, zplane, opq, steps=int(E("HSTEPS", 500)), ROOT=float(E("HROOT", 0.015)), TETHER=float(E("HTETHER", 0.008)), head_c=head_T[0] @ co[B.head & (co[:, 2] > ZEYE)].mean(0) + head_T[1], face_fn=lambda s_: bool(s_[1] < Y_EAR + 0.008 and oval.contains_point((s_[0], s_[2]))))
    new = hv.copy(); cnt = np.zeros(len(hv)); acc = np.zeros_like(hv); np.add.at(acc, Gd.ravel(), Vh.reshape(-1, 3)); np.add.at(cnt, Gd.ravel(), 1.0); new = acc / np.maximum(cnt, 1)[:, None]
    for v, c in zip(hm_.vertices, new): v.co = c
    hm_.update(); print("ВОЛОСЫ: под поверхностью тела %d точек (мин. зазор %+.2f мм), ниже опоры %d (мин. зазор %+.2f мм); длина звеньев прядей: 1%% %.2f, медиана %.2f, 99%% %.2f, макс %.2f от исходной; растянуто более чем на 10%% — %d звеньев из %d" % (hinfo["under_body"], hinfo["min_gap_body_mm"], hinfo["under_plane"], hinfo["min_gap_plane_mm"], *hinfo["stretch_q"], hinfo["stretch_max"], hinfo["n_stretched"], hinfo["n_links"]))
    # --- доля лица (брови — подбородок), закрытая волосами: вид сверху и с обеих сторон
    hm_.calc_loop_triangles(); HV = np.array([v.co[:] for v in hm_.vertices]); HT = np.array([t.vertices[:] for t in hm_.loop_triangles]); uvd = hm_.uv_layers[0].data; HUV = np.array([[uvd[l].uv[:] for l in t.loops] for t in hm_.loop_triangles])
    bvhair = BVHTree.FromPolygons(HV.tolist(), HT.tolist()); THh, TWh = ATEX.shape
    def opaque_hit(p, d):
        org = Vector(p) + Vector(d) * 0.0005
        for _ in range(8):
            h_ = bvhair.ray_cast(org, Vector(d), 1.0)
            if h_[0] is None: return False
            t_ = HT[h_[2]]; A_, B_, C_ = HV[t_]; v0, v1, v2 = B_ - A_, C_ - A_, np.array(h_[0]) - A_; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01
            bb = (d11 * d20 - d01 * d21) / den; cc = (d00 * d21 - d01 * d20) / den; uv = HUV[h_[2]][0] * (1 - bb - cc) + HUV[h_[2]][1] * bb + HUV[h_[2]][2] * cc
            if ATEX[int(np.clip(uv[1], 0, 0.9999) * THh), int((uv[0] % 1.0) * TWh)] > 0.5: return True
            org = h_[0] + Vector(d) * 0.0003
        return False
    _mask(False); Vf_, Tf_, Nf_ = ev_mesh(o); _mask(True); nnf = NN_FULL
    zbrow = float(P478[[105, 334], 2].mean()); zchin = float(P478[152, 2]); facev = np.array([(co[k][1] < Y_EAR and oval.contains_point((co[k][0], co[k][2])) and zchin - 0.002 <= co[k][2] <= zbrow + 0.004 and B.head[k] and ear_w[k] < 0.3) for k in nnf])
    FACECOV = {}
    for nmv, dv in (("сверху", (0, 0, 1.0)), ("сбоку слева", (1.0, 0, 0)), ("сбоку справа", (-1.0, 0, 0))):
        idx = np.nonzero(facev & (Nf_ @ np.array(dv) > 0.05))[0]; cov = sum(opaque_hit(Vf_[k], dv) for k in idx); FACECOV[nmv] = (cov, len(idx))
    # --- волосы ниже уровня затылка: на коврике
    opq_v = np.zeros(len(hv)); np.maximum.at(opq_v, Gd.ravel(), opq.ravel()); zocc = float(Vf_[B.head[nnf], 2].min()); gapm = new[:, 2] - zplane(new[:, 0], new[:, 1]); lowh = (opq_v > 0.5) & (new[:, 2] < zocc)
    HAIRMAT = (int(lowh.sum()), float(((gapm[lowh] >= 0.001) & (gapm[lowh] <= 0.003)).mean() * 100) if lowh.any() else float("nan"), float(gapm[lowh].max() * 1e3) if lowh.any() else float("nan"))

# ---- контроль контактов (вычисленные сетки)
zn_ = zones(); pg = palm_gap(); _mask(False); Vs, Ts, Ns = ev_mesh(o); _mask(True); nn = NN_FULL
def surf_gap(pts_mask, tri_mask_v, extra=None):
    Tk = Ts[tri_mask_v[Ts].all(1)]; bv = BVHTree.FromPolygons(Vs.tolist(), Tk.tolist()); dm = 1e9
    for q in Vs[pts_mask]:
        l, nr, ti, d = bv.find_nearest(Vector(q)); dm = min(dm, (Vector(q) - l).dot(nr))
    return dm
wsum = lambda pref: sum(W[:, ix[k]] for k in rig.names if k.startswith(pref))
chin_g = surf_gap(B.chin[nn], B.back[nn]); legL = (wsum(("thigh.L", "shin.L", "foot.L", "toe.L")) > 0.5); legR = (wsum(("thigh.R", "shin.R", "foot.R", "toe.R")) > 0.5)
kdL = cKDTree(Vs[legL[nn]]); dLR = kdL.query(Vs[legR[nn]])[0].min(); xgap = Vs[legL[nn]][:, 0].min() - Vs[legR[nn]][:, 0].max()
_mask(True)
rest_leg = cKDTree(kd_rest.data[legL]).query(kd_rest.data[legR])[0].min()
# одежда: кожа сквозь ткань / ткань под видимой кожей
Vv, Tv, Nv = ev_mesh(o); bvis = BVHTree.FromPolygons(Vv.tolist(), Tv.tolist()); cl = {}; own_v = ~((B.w_hand > 0.5) | (B.w_fore > 0.5) | (B.w_head > 0.5))[NN_MASK]; Tvo = Tv[own_v[Tv].all(1)]; bvis = BVHTree.FromPolygons(Vv.tolist(), Tvo.tolist())
for g_ in gar:
    Vg_, Tg_, _ = ev_mesh(g_); under = 0
    for p_ in Vg_[::3]:
        r_ = bvis.find_nearest(Vector(p_), 0.01)
        if r_[0] is not None and (Vector(p_) - r_[0]).dot(r_[1]) < -0.0003: under += 1
    bg_ = BVHTree.FromPolygons(Vg_.tolist(), Tg_.tolist()); poke = 0
    for p_, nr_ in zip(Vv[own_v], Nv[own_v]):
        r_ = bg_.find_nearest(Vector(p_), 0.02)
        if r_[0] is None: continue
        dv = np.array(r_[0]) - p_; sd_ = float(dv @ nr_); tang = np.linalg.norm(dv - sd_ * nr_)
        if tang <= 0.002 + 0.15 * abs(sd_) and sd_ < 0: poke += 1
    cl[g_.name] = (under, poke)
hz = None
if hinfo is not None: hvv = np.array([v.co[:] for v in bpy.data.objects["hair"].data.vertices]); hz = float((hvv[:, 2] - zplane(hvv[:, 0], hvv[:, 1])).min())
print("\nКОНТРОЛЬ ПОЗЫ (сглаженные сетки; зазор / заглубление, мм):")
rows = [("затылок (кожа) — коврик (между ними волосы)", zn_["голова (кожа)"]), ("волосы — опора (коврик/пол)", hz), ("шея — коврик", zn_["шея (кожа)"]), ("верх спины, плечи (кожа под тканью) — коврик", zn_["плечи/спина (кожа, вся)"]),
        ("плечо L под рукавом (кожа) — коврик", zn_["плечо L под рукавом (кожа)"]), ("плечо R под рукавом (кожа) — коврик", zn_["плечо R под рукавом (кожа)"]), ("локоть L (кожа) — коврик", zn_["локоть L (кожа)"]), ("локоть R (кожа) — коврик", zn_["локоть R (кожа)"]),
        ("ткань топа (плечи, рукава) — коврик", zn_["ткань: top"])]
for nm_, v_ in rows:
    if v_ is not None: print("   %-52s %+7.2f / %.2f" % (nm_, v_ * 1e3, max(0.0, -v_ * 1e3)))
for k_ in ("ладонь L", "ладонь R", "пальцы L", "пальцы R", "большой палец L", "большой палец R", "предплечье L", "предплечье R"): print("   %-52s %+7.2f / %.2f" % (k_ + " — спина (кожа; между ними ткань 1,6 мм)", pg[k_][0], max(0.0, -pg[k_][0])))
print("   %-52s %7d" % ("точек ткани внутри кистей/предплечий", int(pg["ткань внутри кистей, точек"][0])))
for k_ in ("основание ладони L", "основание ладони R"): print("   %-52s %+7.2f / %.2f" % (k_ + " — спина (кожа)", pg[k_][0], max(0.0, -pg[k_][0])))
for k_ in ("основание ладони L", "основание ладони R", "пальцы L", "пальцы R"): print("   %-52s %+7.2f / %.2f" % (k_ + " — наружная поверхность ткани", pg[k_ + " (до ткани)"][0], max(0.0, -pg[k_ + " (до ткани)"][0])))
if hinfo is not None:
    for k_, (c_, t_) in FACECOV.items(): print("   лицо (брови — подбородок), закрыто волосами, вид %-13s %5.1f %% (%d из %d точек)" % (k_ + ":", 100.0 * c_ / max(t_, 1), c_, t_))
    print("   волосы ниже уровня затылка: точек %d, из них с зазором до опоры 1–3 мм %.0f %%, наибольший зазор %.1f мм" % HAIRMAT)
print("   %-52s %+7.2f / %.2f" % ("подбородок — грудь (кожа)", chin_g * 1e3, max(0.0, -chin_g * 1e3)))
print("   %-52s %+7.2f (в исходной стойке %.2f)" % ("ноги между собой: наименьшее расстояние L–R", dLR * 1e3, rest_leg * 1e3))
for k_, (u_, p_) in cl.items(): print("   одежда %-9s: точек ткани под видимой кожей %d; видимой кожи сквозь ткань %d" % (k_, u_, p_))
# ---- деформации: длины сегментов и обхваты до/после
def seg(nm_, a_, b_): return float(np.linalg.norm(rig.joint(G_, b_) - rig.joint(G_, a_))), float(np.linalg.norm(rig.B[b_][1] - rig.B[a_][1]))
print("\nДЛИНЫ СЕГМЕНТОВ, мм (поза / исходная): " + "; ".join("%s %.1f / %.1f" % (nm_, *[x * 1e3 for x in seg(nm_, a_, b_)]) for nm_, a_, b_ in (("плечо", "upper_arm.L", "forearm.L"), ("предплечье", "forearm.L", "hand.L"), ("бедро", "thigh.L", "shin.L"), ("голень", "shin.L", "foot.L"), ("шея", "spine.004", "spine.006"))))
def gir(names, bone, fr):
    sel = (sum(W[:, ix[k]] for k in names) > 0.5)[NN_FULL]; a0_ = rig.B[bone][1]; b0_ = rig.tail[bone]; c0 = a0_ + (b0_ - a0_) * fr; g0 = PF.girth(VS_REST[sel], c0, b0_ - a0_, 0.006)
    Rg, hg = G_[bone]; c1 = Rg @ (c0 - a0_) + hg; g1 = PF.girth(Vs[sel], c1, Rg @ (b0_ - a0_), 0.006); return g0, g1
print("ОБХВАТЫ по сглаженной сетке, мм (исходная → поза, изменение):")
for nm_, names, bone, fr in (("плечо, 50 % длины", ("upper_arm.L#1", "upper_arm.L"), "upper_arm.L", 0.50), ("плечо, 62 %", ("upper_arm.L#1", "upper_arm.L"), "upper_arm.L", 0.62), ("плечо, 74 % (над локтем)", ("upper_arm.L#1", "upper_arm.L"), "upper_arm.L", 0.74), ("предплечье, 30 % (под локтем)", ("forearm.L#1", "forearm.L#2"), "forearm.L", 0.30), ("предплечье, 55 %", ("forearm.L#1", "forearm.L#2"), "forearm.L", 0.55),
                             ("бедро, 40 %", ("thigh.L#1", "thigh.L"), "thigh.L", 0.40), ("бедро, 60 %", ("thigh.L#1", "thigh.L"), "thigh.L", 0.60), ("голень, 40 %", ("shin.L",), "shin.L", 0.4), ("шея", ("spine.004", "spine.005", "spine.006"), "spine.005", 0.5)):
    g0, g1 = gir(names, bone, fr); print("   %-30s %6.1f → %6.1f  (%+.1f %%)" % (nm_, g0 * 1e3, g1 * 1e3, 100 * (g1 / g0 - 1)))
_sel = (W[:, ix["upper_arm.L#1"]] > 0.5); _a0 = rig.B["upper_arm.L"][1]; _ax0 = rig.axis["upper_arm.L"]; _r0 = np.linalg.norm(np.cross(co[_sel] - _a0, _ax0), axis=1); _Rg, _hg = G_["upper_arm.L"]; _r1 = np.linalg.norm(np.cross(Pb[_sel] - _hg, _Rg @ _ax0), axis=1)
print("   дельтовидная область (плечо у сустава): средний радиус от оси кости %.1f → %.1f мм (%+.1f %%)" % (_r0.mean() * 1e3, _r1.mean() * 1e3, 100 * (_r1.mean() / _r0.mean() - 1)))
# где ткань оказалась под видимой кожей
for g_ in gar:
    Vg_, Tg_, _ = ev_mesh(g_); ng = NN_GAR[g_.name]; bad = []
    for k_, p_ in enumerate(Vg_[::3]):
        r_ = bvis.find_nearest(Vector(p_), 0.01)
        if r_[0] is not None and (Vector(p_) - r_[0]).dot(r_[1]) < -0.0003: bad.append((k_ * 3, (Vector(p_) - r_[0]).dot(r_[1])))
    if bad:
        bi = np.array([b[0] for b in bad]); dep = np.array([b[1] for b in bad]); zr = co[ng[bi], 2]; wa = B.w_arm[ng[bi]]
        print("   %s под видимой кожей: у воротника (исх. высота > %.2f) %d, у края рукава %d, прочие %d; глубина до %.1f мм, медиана %.1f мм" % (g_.name, J["spine.003_tail"][2] - 0.06, int(((zr > J["spine.003_tail"][2] - 0.06) & (wa < 0.3)).sum()), int((wa >= 0.3).sum()), int(((zr <= J["spine.003_tail"][2] - 0.06) & (wa < 0.3)).sum()), -dep.min() * 1e3, -np.median(dep) * 1e3))
xA = R["xA"]; print("\nУГЛЫ: наклон нижней части корпуса %.0f° к полу; Т12 %+.1f°, Т8 %+.1f°, шейно-грудной %.1f°, средний шейный %.1f°, голова %.1f° (сумма сгибания шеи %.1f°); ключицы: подъём %.1f°, отведение назад %.1f°; тазобедренные %+.1f° (сгибание), колени %.0f°, голеностоп %.0f° (носок вытянут), пальцы стоп %.0f°" % (TILT, *xA[:5], xA[2] + xA[3] + xA[4], xA[5], xA[6], R["hip"], float(E("KNEE", 0.0)), float(E("ANKLE", 48.0)), float(E("TOE", 18.0))))
for sd in "LR": d_ = R["arms"][sd]; print("   рука %s: локоть %.0f°, пронация предплечья %+.0f°, запястье %.0f°, пальцы %+.0f°, большой палец %.0f°; ладонь на уровне %.2f м исходной высоты" % (sd, d_["e"], d_["pron"], d_["wang"], math.degrees(d_["y"][7]), math.degrees(d_["y"][8]), d_["zlev"]))
np.savez(S + "reom/P1_pose.npz", troot=troot, head_R=head_T[0], head_t=head_T[1], Pb=Pb, **{"pose_" + k: v for k, v in R["p"].items()})
bpy.ops.wm.save_as_mainfile(filepath=a[1]); print("POSE_SAVED")
