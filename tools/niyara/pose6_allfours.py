"""Поза Нияры «на четвереньках» (фото 6 заказчика): руки прямые вертикально, ладони плашмя под плечами, бёдра вертикально,
голени и тыльные стороны стоп на коврике; спина почти горизонтально со слабым прогибом в пояснице, шея — продолжение позвоночника.
Корень и наклон корпуса, подъём голеней и угол стоп решаются по контактам с ковриком; одежда — теми же весами с восстановлением
отступа; волосы — по силе тяжести (pose6_hair.settle2). python pose6_allfours.py -- src.blend dst.blend"""
import bpy, bmesh, sys, os, math, time, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work")
import pose6_fk as PF, pose6_common as PC, pose6_hair as PH, reomlib as RL
from pose6_fk import RX, RY, RZ, rot, rotvec, mirror, I3
T0 = time.time(); a = sys.argv[sys.argv.index("--") + 1:]; E = os.environ.get
ZM = 0.006; MAT_W, MAT_L = 0.61, 1.83
bpy.ops.wm.open_mainfile(filepath=a[0])
HSHIFT = np.zeros(3)
if "hair" in bpy.data.objects:
    _ho = bpy.data.objects["hair"]; HSHIFT = np.array(_ho.matrix_world.translation[:]); _ho.data.transform(_ho.matrix_world); _ho.matrix_world = Matrix.Identity(4)
if "brows" in bpy.data.objects:
    _bo = bpy.data.objects["brows"]
if "hair_t" in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects["hair_t"])
o = bpy.data.objects["cm_reom"]; B = PC.Body(o); rig = B.rig; co = B.co; W = rig.Wd; ix = rig.idx; n = len(co); J = rig.J; nrm0 = B.nrm
gar = [bpy.data.objects[k] for k in ("top", "leggings") if k in bpy.data.objects]
def ev_mesh(ob):
    dg_ = bpy.context.evaluated_depsgraph_get(); m = ob.evaluated_get(dg_).to_mesh(); m.calc_loop_triangles()
    V = np.array([v.co[:] for v in m.vertices]); Tr = np.array([t.vertices[:] for t in m.loop_triangles]); N = np.array([v.normal[:] for v in m.vertices]); ob.evaluated_get(dg_).to_mesh_clear(); return V, Tr, N
# ---------------- толщина слоя одежды над кожей (исходная стойка)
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
COV = layer > 0; FAB = 0.0016; lay = np.where(COV, FAB, 0.0)
print("слой одежды над кожей: покрыто вершин %d, средняя толщина %.1f мм" % (COV.sum(), layer[COV].mean() * 1e3))
# ---------------- руки
class Arm:
    def __init__(self, sd):
        self.sd = sd; self.sx = 1.0 if sd == "L" else -1.0; suf = "." + sd; nm = lambda pre: [k for k in rig.names if k.startswith(pre) and (k.endswith(suf) or (suf + "#") in k)]
        wof = lambda names: W[:, [ix[k] for k in names]].sum(1)
        self.arm = wof(nm(("upper_arm", "forearm", "hand", "f_", "thumb"))) > 0.5; self.hand = wof(nm(("hand", "f_", "thumb"))) > 0.5; self.fore = wof(nm(("forearm",))) > 0.5; self.upper = wof(nm(("upper_arm",))) > 0.5
        self.fdir = J["palm.02%s_tail" % suf] - rig.B["hand" + suf][1]; self.fdir /= np.linalg.norm(self.fdir); r = J["palm.01%s_tail" % suf] - J["palm.04%s_tail" % suf]; r -= self.fdir * (r @ self.fdir); self.rdir = r / np.linalg.norm(r)
        self.pn = self.sx * np.cross(self.fdir, self.rdir)
        self.palm = (W[:, ix["hand" + suf]] > 0.5) & (nrm0 @ self.pn > 0.5); wth = wof(nm(("thumb",))); self.thumb = wth > 0.5
        self.fing = self.hand & (W[:, ix["hand" + suf]] < 0.5) & (nrm0 @ self.pn > 0.5) & (wth < 0.3)
        self.a0 = rig.axis["upper_arm" + suf]; self.f0 = rig.axis["forearm" + suf]; h = np.cross(self.a0, self.f0); self.e_rest = math.asin(min(1.0, np.linalg.norm(h))); self.h0 = h / np.linalg.norm(h)
        self.curl_ax = np.cross(self.fdir, self.pn); self.FING = [k for k in rig.B if k.startswith("f_") and k.endswith(suf)]; td = rig.axis["thumb.01" + suf]; t = np.cross(td, self.rdir); self.th_ax = t / np.linalg.norm(t)
        self.Lu = float(np.linalg.norm(rig.B["forearm" + suf][1] - rig.B["upper_arm" + suf][1])); self.Lf = float(np.linalg.norm(rig.B["hand" + suf][1] - rig.B["forearm" + suf][1]))
        pc = co[self.palm].mean(0); self.heel = self.palm & ((co - pc) @ self.fdir < 0)
        Q_ = co[self.palm] - pc; ev, evec = np.linalg.eigh(Q_.T @ Q_); npl = evec[:, 0] * (1 if evec[:, 0] @ self.pn > 0 else -1); fp = self.fdir - npl * (self.fdir @ npl); fp /= np.linalg.norm(fp)
        self.H0p = np.stack([fp, self.sx * np.cross(npl, fp), npl], 1); self.npl = npl
ARMS = {sd: Arm(sd) for sd in "LR"}
print("руки: плечо %.0f мм, предплечье %.0f мм; ладонная нормаль L %s; вершин ладони %d, подушечек пальцев %d" % (ARMS["L"].Lu * 1e3, ARMS["L"].Lf * 1e3, ARMS["L"].pn.round(2), ARMS["L"].palm.sum(), ARMS["L"].fing.sum()))
def rmin(a_, b_):
    """Кратчайший поворот, переводящий направление a_ в b_."""
    a_ = a_ / np.linalg.norm(a_); b_ = b_ / np.linalg.norm(b_); v = np.cross(a_, b_); s = np.linalg.norm(v); c = float(a_ @ b_)
    if s < 1e-9: return I3.copy() if c > 0 else rot(np.cross(a_, [1, 0, 0]) if abs(a_[0]) < 0.9 else np.cross(a_, [0, 1, 0]), math.pi)
    return rot(v / s, math.atan2(s, c))
def arm_bones(A, p, G, Gu, e, Gh, curl, thumb):
    suf = "." + A.sd; Rp = G["shoulder" + suf][0]; hinge = rot(A.h0, e); Q = (Gu @ hinge).T @ Gh; sw, th = PF.swing_twist(Q.T, A.f0); pron = -th; wrist = sw.T
    p["upper_arm" + suf] = Rp.T @ Gu; p["forearm" + suf] = hinge @ rot(A.f0, pron); p["hand" + suf] = wrist
    for k in A.FING: p[k] = rot(A.curl_ax, curl * (0.6 if ".01." in k else 1.0))
    p["thumb.01" + suf] = rot(A.th_ax, thumb); return pron, wrist
H0 = {sd: A.H0p for sd, A in ARMS.items()}
# ---------------- параметры позы
L1, L2, T3 = float(E("L1", 7.0)), float(E("L2", 5.0)), float(E("T3", -2.0))          # прогиб поясницы (разгибание), грудной отдел
N4, N5, H6 = float(E("N4", 6.0)), float(E("N5", 8.0)), float(E("H6", 6.0))          # шея и голова: лёгкое разгибание — взгляд вперёд-вниз
HADJ = {sd: np.array([0.0, 0.0, 0.0, math.radians(-6.0), math.radians(20.0)]) for sd in "LR"}
PRO = float(E("PRO", 6.0)); ELEV = float(E("ELEV", 0.0)); ELB = float(E("ELB", 3.0)); FOUT = float(E("FOUT", 10.0)); TWIST = float(E("ATW", 45.0)); KW = float(E("KNEEW", 0.0))
def build(x, full=False):
    pitch, tz, beta, gam, ty = x
    p = {"spine": RX(pitch), "spine.001": RX(-L1), "spine.002": RX(-L2), "spine.003": RX(T3), "spine.004": RX(N4), "spine.005": RX(N5), "spine.006": RX(H6)}
    p["shoulder.L"] = RZ(-PRO) @ RY(ELEV); p["shoulder.R"] = mirror(p["shoulder.L"])
    troot = np.array([0.0, ty, tz]); T = rig.fk(p, troot); G = T[2]
    # ноги: бедро вертикально вниз (колено под тазобедренным суставом), голень назад с подъёмом beta, стопа тыльной стороной вниз (угол gam к коврику)
    Rsp = G["spine"][0]
    for sd, sx in (("L", 1.0), ("R", -1.0)):
        suf = "." + sd; dth = np.array([sx * KW, 0.0, -1.0]); dth /= np.linalg.norm(dth); Gt = rmin(rig.axis["thigh" + suf], dth); p["thigh" + suf] = Rsp.T @ Gt
        dsh = np.array([0.0, math.cos(math.radians(beta)), math.sin(math.radians(beta))]); Gs = rmin(rig.axis["shin" + suf], dsh) ; p["shin" + suf] = Gt.T @ Gs
        dft = np.array([0.0, math.cos(math.radians(gam)), -math.sin(math.radians(gam))]); Gf = rmin(Gs @ rig.axis["foot" + suf], dft) @ Gs; p["foot" + suf] = Gs.T @ Gf
        p["toe" + suf] = RX(float(E("TOE", 8.0)))
    T = rig.fk(p, troot); G = T[2]; info = {}
    for sd, A in ARMS.items():
        suf = "." + sd; Sj = rig.joint(G, "upper_arm" + suf)
        ua = np.array([0.0, 0.0, -1.0]); Gu = rot(ua, math.radians(A.sx * TWIST)) @ rmin(A.a0, ua)
        e = math.radians(ELB) - A.e_rest
        ft = np.array([A.sx * math.sin(math.radians(FOUT)), -math.cos(math.radians(FOUT)), 0.0]); pt = np.array([0.0, 0.0, -1.0]); rt = A.sx * np.cross(pt, ft); Gh = np.stack([ft, rt, pt], 1) @ H0[sd].T
        hy = HADJ[sd]; pron, wrist = arm_bones(A, p, G, Gu, e, rotvec(hy[:3]) @ Gh, hy[3], hy[4])
        info[sd] = (math.degrees(pron), math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(wrist) - 1) / 2)))))
    T = rig.fk(p, troot); return p, T, troot, info
GRP = {}
for sd in "LR":
    for b_, cols in (("upper_arm", ("upper_arm.%s", "upper_arm.%s#1")), ("forearm", ("forearm.%s", "forearm.%s#1", "forearm.%s#2")), ("thigh", ("thigh.%s", "thigh.%s#1")), ("shin", ("shin.%s",))):
        GRP["%s.%s" % (b_, sd)] = [ix[c_ % sd] for c_ in cols]
GN = list(GRP); GW = np.stack([W[:, GRP[g]].sum(1) for g in GN], 1); GDOM = GW.argmax(1); GMAX = GW.max(1); VOLSEL = np.nonzero(GMAX > 0.35)[0]
A0 = np.array([rig.B[g][1] for g in GN]); AX0 = np.array([rig.axis[g] for g in GN]); _d = co[VOLSEL] - A0[GDOM[VOLSEL]]; _rr0 = _d - (_d * AX0[GDOM[VOLSEL]]).sum(1)[:, None] * AX0[GDOM[VOLSEL]]; R0V = np.linalg.norm(_rr0, axis=1)
VOLK = np.array([float(E("VOLKL", 2.0)) if GN[g].startswith(("thigh", "shin")) else float(E("VOLKA", 1.0)) for g in GDOM[VOLSEL]])          # ноги — сильнее (колено 98°), руки — как есть
def skinfix(T):
    P_ = rig.skin(co, W, T); G_ = T[2]; g = GDOM[VOLSEL]; hg = np.array([G_[n_][1] for n_ in GN]); ax1 = np.array([G_[n_][0] @ rig.axis[n_] for n_ in GN])
    d_ = P_[VOLSEL] - hg[g]; rr = d_ - (d_ * ax1[g]).sum(1)[:, None] * ax1[g]; r1 = np.linalg.norm(rr, axis=1); add = np.maximum(R0V - r1, 0.0) * VOLK * np.clip((GMAX[VOLSEL] - 0.35) / 0.3, 0, 1)
    P_[VOLSEL] += rr / np.maximum(r1, 1e-6)[:, None] * add[:, None]; return P_
legL = (sum(W[:, ix[k]] for k in rig.names if k.startswith(("thigh.L", "shin.L", "foot.L", "toe.L"))) > 0.5); legR = (sum(W[:, ix[k]] for k in rig.names if k.startswith(("thigh.R", "shin.R", "foot.R", "toe.R"))) > 0.5)
w_shin = sum(W[:, ix[k]] for k in rig.names if k.startswith("shin")); w_foot = sum(W[:, ix[k]] for k in rig.names if k.startswith(("foot", "toe")))
shinm = (w_shin > 0.5); footm = (w_foot > 0.5)
handm = B.w_hand > 0.5; palmm = ARMS["L"].palm | ARMS["R"].palm | ARMS["L"].fing | ARMS["R"].fing
corr = {"palm": 0.0, "knee": 0.0, "foot": 0.0}
def contacts(P):
    zs = P[:, 2] - lay
    return dict(palm_L=float(zs[ARMS["L"].hand].min()) - ZM - corr["palm"], palm_R=float(zs[ARMS["R"].hand].min()) - ZM - corr["palm"], knee=float(zs[shinm].min()) - ZM - corr["knee"], foot=float(zs[footm].min()) - ZM - corr["foot"],
                hipy=float(np.mean([P[:, 1][legL].mean(), P[:, 1][legR].mean()])))
def solve():
    def res(x):
        p, T, tr, info = build(x); P = skinfix(T); c = contacts(P)
        return [(c["palm_L"] - 0.0004) / 0.0005, (c["palm_R"] - 0.0004) / 0.0005, (c["knee"] - 0.0003) / 0.0005, (c["foot"] - 0.0004) / 0.0005, 0.02 * (x[2] - 4.0), 0.01 * (x[3] - 12.0), (x[4] - Y0) / 0.05]
    x0 = [88.0, -0.30, 4.0, 12.0, 0.0]; lo = [50, -0.9, -2, -10, -1.0]; hi = [130, 0.3, 25, 60, 1.0]
    r = least_squares(res, x0, bounds=(lo, hi), diff_step=1e-3); return r.x, r
def solve_hands(x):
    for sd, A in ARMS.items():
        sel = np.nonzero(A.hand)[0]; ca = co[sel]; Wa = W[sel]; pidx = np.nonzero(A.palm[sel])[0]; u_ = (ca[pidx] - ca[pidx].mean(0)) @ A.fdir; v_ = (ca[pidx] - ca[pidx].mean(0)) @ A.rdir
        quad = [pidx[(u_ >= 0) & (v_ >= 0)], pidx[(u_ >= 0) & (v_ < 0)], pidx[(u_ < 0) & (v_ >= 0)], pidx[(u_ < 0) & (v_ < 0)]]; fmask = A.fing[sel]
        tips = [np.nonzero(fmask & (Wa[:, ix["%s.03.%s" % (f, sd)]] + Wa[:, ix["%s.02.%s" % (f, sd)]] > 0.5))[0] for f in ("f_index", "f_middle", "f_ring", "f_pinky")]
        def heights(y):
            HADJ[sd] = y; p, T, tr, info = build(x); Pa = rig.skin(ca, Wa, T); z = Pa[:, 2]; zp = min(z[q].min() for q in quad); return z, zp, np.array([z[t].min() - zp for t in tips if len(t)]), np.array([z[q].min() - zp for q in quad])
        best = None
        for cdeg in np.arange(-30, 31, 2.0):
            y = HADJ[sd].copy(); y[:3] = 0.0; y[3] = math.radians(cdeg); z, zp, dt, dq = heights(y); cost = float(np.abs(dt - 0.0005).max())
            if best is None or cost < best[0]: best = (cost, y.copy(), dt, dq)
        HADJ[sd] = best[1]; thm = np.nonzero(Wa[:, [ix[k] for k in rig.names if k.startswith("thumb") and k.endswith("." + sd)]].sum(1) > 0.5)[0]; bt = None
        for tdeg in np.arange(-30, 91, 3.0):                  # большой палец: подушечка на уровне ладони (не упирается в коврик)
            y = HADJ[sd].copy(); y[4] = math.radians(tdeg); z, zp, dt, dq = heights(y); dth = z[thm].min() - zp; cost = abs(dth - 0.001)
            if bt is None or cost < bt[0]: bt = (cost, y.copy(), dth)
        HADJ[sd] = bt[1]; print("   кисть %s: большой палец %+.0f°, его нижняя точка выше ладони на %.1f мм" % (sd, math.degrees(bt[1][4]), bt[2] * 1e3))
        z, zp, dt, dq = heights(HADJ[sd])
        print("   кисть %s: пальцы %+.0f°; ладонь по четвертям выше нижней точки ладони на %s мм, подушечки пальцев %s мм" % (sd, math.degrees(best[1][3]), (dq * 1e3).round(1), (dt * 1e3).round(1)))
Y0 = 0.0
x, r = solve(); p, T, troot, info = build(x); P = skinfix(T)
# центр фигуры — посередине коврика по длине
yc = 0.5 * (P[:, 1].min() + P[:, 1].max()); Y0 = -yc + x[4]
for it_ in range(3): x, r = solve(); solve_hands(x)
x, r = solve(); p, T, troot, info = build(x); P = skinfix(T)
c = contacts(P); G = T[2]
print("РЕШЕНИЕ (%.0f с): наклон корпуса (spine) %.1f°, корень z %.3f м, подъём голеней %.1f°, стопы к коврику %.1f°; контакты, мм: ладонь L %+.2f, R %+.2f, колени %+.2f, стопы %+.2f" % (time.time() - T0, x[0], x[1], x[2], x[3], c["palm_L"] * 1e3, c["palm_R"] * 1e3, c["knee"] * 1e3, c["foot"] * 1e3))
for sd in "LR": print("   рука %s: пронация %+.0f°, запястье %.0f°" % (sd, *info[sd]))
def angles(G):
    out = {}
    for sd in "LR":
        suf = "." + sd; S_ = rig.joint(G, "upper_arm" + suf); E_ = rig.joint(G, "forearm" + suf); W_ = rig.joint(G, "hand" + suf); H_ = rig.joint(G, "thigh" + suf); K_ = rig.joint(G, "shin" + suf); A_ = rig.joint(G, "foot" + suf)
        u, f_ = E_ - S_, W_ - E_; out["локоть " + sd] = math.degrees(math.acos(np.clip(u @ f_ / np.linalg.norm(u) / np.linalg.norm(f_), -1, 1)))
        t_, s_ = K_ - H_, A_ - K_; out["колено " + sd] = 180 - math.degrees(math.acos(np.clip(-t_ @ s_ / np.linalg.norm(t_) / np.linalg.norm(s_), -1, 1)))
        out["рука от вертикали " + sd] = math.degrees(math.acos(np.clip(-(W_ - S_)[2] / np.linalg.norm(W_ - S_), -1, 1))); out["бедро от вертикали " + sd] = math.degrees(math.acos(np.clip(-(K_ - H_)[2] / np.linalg.norm(K_ - H_), -1, 1)))
        out["запястье под плечом (dx, dy), мм " + sd] = ((W_ - S_)[0] * 1e3, (W_ - S_)[1] * 1e3); out["колено под тазобедренным (dx, dy), мм " + sd] = ((K_ - H_)[0] * 1e3, (K_ - H_)[1] * 1e3)
        fa = rig.tail_pos(G, "foot" + suf) - A_; out["стопа к голени " + sd] = math.degrees(math.acos(np.clip(fa @ s_ / np.linalg.norm(fa) / np.linalg.norm(s_), -1, 1)))
    hip = 0.5 * (rig.joint(G, "thigh.L") + rig.joint(G, "thigh.R")); sh = 0.5 * (rig.joint(G, "upper_arm.L") + rig.joint(G, "upper_arm.R")); v = sh - hip
    out["линия таз–плечи к горизонтали"] = math.degrees(math.atan2(v[2], -v[1])); hd = rig.tail_pos(G, "spine.006") - rig.joint(G, "spine.006"); out["голова: ось к горизонтали (вперёд)"] = math.degrees(math.atan2(hd[2], -hd[1]))
    return out
for k_, v_ in angles(G).items(): print("   %s: %s" % (k_, ("%.1f" % v_) if not isinstance(v_, tuple) else "(%+.0f, %+.0f)" % v_))
np.savez(S + "reom/P6_solve.npz", x=x, P=P)
if E("STAGE1"): raise SystemExit
# ================= запись: тело, одежда (теми же весами, с восстановлением отступа от кожи), брови
gar_rest = {g_.name: np.array([v.co[:] for v in g_.data.vertices]) for g_ in gar}; Wg = {k: rig.transfer(v) for k, v in gar_rest.items()}
bv_rest = BVHTree.FromPolygons(co.tolist(), B.skin_polys); d0g = {}
for k, Pg in gar_rest.items():
    d0 = np.zeros(len(Pg))
    for i, q in enumerate(Pg): l, nr, _, _ = bv_rest.find_nearest(Vector(q)); d0[i] = (Vector(q) - l).dot(nr)
    d0g[k] = d0
TIGHT = {k: (v[:, 2] > J["spine.003_tail"][2] - 0.045) & (np.hypot(v[:, 0], v[:, 1] - J["spine.003_tail"][1]) < 0.11) for k, v in gar_rest.items()}
HAND_POLYS = [q for q in B.polys if all(B.w_hand[v] > 0.5 for v in q)]
OWN_POLYS = [q for q in B.skin_polys if not any(B.w_hand[v] > 0.5 or B.w_fore[v] > 0.5 or B.w_head[v] > 0.5 for v in q)]
brow0 = bpy.data.objects["brows"].matrix_world.copy() if "brows" in bpy.data.objects else None
def apply(P, T):
    Rs, ts, G = T
    for v, c_ in zip(o.data.vertices, P): v.co = c_
    o.data.update(); bv1 = BVHTree.FromPolygons(P.tolist(), OWN_POLYS); out = {}
    for g_ in gar:
        Pg = rig.skin(gar_rest[g_.name], Wg[g_.name], T); d0 = d0g[g_.name]; nf = 0
        for it in range(3):
            for i in range(len(Pg)):
                l, nr, _, _ = bv1.find_nearest(Vector(Pg[i])); d1 = (Vector(Pg[i]) - l).dot(nr); tg = max(d0[i], 0.0015) if not TIGHT[g_.name][i] else 0.0015
                if d1 < tg - 1e-5 or d1 > tg + 0.003: Pg[i] = np.array(l + nr * (tg if d1 < tg else tg + 0.003)); nf += it == 0
        low = Pg[:, 2] < ZM + 0.0014; Pg[low, 2] = ZM + 0.0014
        for v, c_ in zip(g_.data.vertices, Pg): v.co = c_
        g_.data.update(); out[g_.name] = (nf, int(low.sum()))
    ih = ix["spine.006"]; M = Matrix.Identity(4)
    for r_ in range(3):
        for c_ in range(3): M[r_][c_] = Rs[ih][r_, c_]
        M[r_][3] = ts[ih][r_]
    if brow0 is not None: bpy.data.objects["brows"].matrix_world = M @ brow0
    return out, (Rs[ih], ts[ih])
kd_rest = cKDTree(co)
def _mask(on):
    for m_ in o.modifiers:
        if m_.type == 'MASK': m_.show_viewport = on
_mask(False); VS_REST = ev_mesh(o)[0]; NN_FULL = kd_rest.query(VS_REST)[1]; _mask(True); NN_MASK = kd_rest.query(ev_mesh(o)[0])[1]
def zones():
    _mask(False); Vs, Ts, Ns = ev_mesh(o); _mask(True); nn = NN_FULL; zs = Vs[:, 2] - ZM; mn = lambda m: float(zs[m].min()) if m.any() else float("nan"); out = {}
    for sd in "LR":
        A = ARMS[sd]; out["кисть " + sd] = mn(A.hand[nn]); out["ладонь " + sd] = mn(A.palm[nn]); out["пальцы " + sd] = mn(A.fing[nn])
    out["колени/голени (кожа под тканью)"] = mn(shinm[nn]); out["стопы"] = mn(footm[nn]); out["корпус"] = mn(B.trunk[nn]); out["голова"] = mn(B.head[nn])
    for g_ in gar: Vg_, _, _ = ev_mesh(g_); out["ткань: " + g_.name] = float((Vg_[:, 2] - ZM).min())
    return out, Vs, Ts, nn
for ps in range(int(E("PASSES", 3))):
    p, T, troot, info = build(x); P = skinfix(T); fixed, head_T = apply(P, T); zn, Vs, Ts, nn = zones()
    print("ПРОХОД %d (%.0f с): зазоры до коврика (сглаженные сетки), мм: %s" % (ps, time.time() - T0, "; ".join("%s %+.2f" % (k, v * 1e3) for k, v in zn.items())))
    if ps == int(E("PASSES", 3)) - 1: break
    corr["palm"] -= 0.9 * (min(zn["кисть L"], zn["кисть R"]) - 0.0004); corr["knee"] -= 0.9 * (zn["колени/голени (кожа под тканью)"] - FAB - 0.0003); corr["foot"] -= 0.9 * (zn["стопы"] - 0.0004); print("   поправки зон (сглаживание), мм:", {k: round(v * 1e3, 2) for k, v in corr.items()})
    x, r = solve(); solve_hands(x); x, r = solve()
p_final = p; G = T[2]
# ---- коврик и пол
def box(name, sx, sy, z0, z1, col, rough):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); me_ = bpy.data.meshes.new(name); bm.to_mesh(me_); bm.free(); ob_ = bpy.data.objects.new(name, me_); bpy.context.scene.collection.objects.link(ob_)
    ob_.scale = (sx, sy, z1 - z0); ob_.location = (0, 0, 0.5 * (z0 + z1)); m_ = bpy.data.materials.new("ny_" + name); m_.use_nodes = True; b_ = m_.node_tree.nodes["Principled BSDF"]; b_.inputs["Base Color"].default_value = (*[(c_ / 255) ** 2.2 for c_ in col], 1); b_.inputs["Roughness"].default_value = rough; me_.materials.append(m_); return ob_
mat_o = box("yoga_mat", MAT_W, MAT_L, 0.0, ZM, (92, 96, 104), 0.85); bvm = mat_o.modifiers.new("bev", "BEVEL"); bvm.width = 0.002; bvm.segments = 2
floor_o = box("floor", 8.0, 8.0, -0.02, 0.0, (214, 212, 208), 0.6)
MATBOX = (-MAT_W / 2, MAT_W / 2, -MAT_L / 2, MAT_L / 2)
zplane = lambda x_, y_: np.where((x_ > MATBOX[0]) & (x_ < MATBOX[1]) & (y_ > MATBOX[2]) & (y_ < MATBOX[3]), ZM, 0.0)
# ---- одежда: доводка по сглаженным сеткам
def repair():
    out = {}
    for g_ in gar:
        Pg = np.array([v.co[:] for v in g_.data.vertices]); kdg = cKDTree(Pg); nrep = 0
        for it in range(8):
            _mask(True); Vv_, Tv_, Nv_ = ev_mesh(o); own_ = ~((B.w_hand > 0.5) | (B.w_fore > 0.5) | (B.w_head > 0.5))[NN_MASK]; bvo = BVHTree.FromPolygons(Vv_.tolist(), Tv_[own_[Tv_].all(1)].tolist())
            Vg_, Tg_, Ng_ = ev_mesh(g_); push = {}
            for k_, p_ in enumerate(Vg_):
                q = Vector(p_); r_ = bvo.find_nearest(q, 0.012)
                if r_[0] is not None and (q - r_[0]).dot(r_[1]) < -0.0002:
                    for bi in kdg.query(p_, k=3)[1]: push[bi] = max(push.get(bi, 0.0), -(q - r_[0]).dot(r_[1]) + 0.0006)
            bg_ = BVHTree.FromPolygons(Vg_.tolist(), Tg_.tolist())
            for p_, nr_ in zip(Vv_[own_], Nv_[own_]):
                r_ = bg_.find_nearest(Vector(p_), 0.02)
                if r_[0] is None: continue
                dv = np.array(r_[0]) - p_; sd_ = float(dv @ nr_); tang = np.linalg.norm(dv - sd_ * nr_)
                if tang <= 0.002 + 0.15 * abs(sd_) and sd_ < 0:
                    for bi in kdg.query(r_[0][:], k=3)[1]: push[bi] = max(push.get(bi, 0.0), -sd_ + 0.0008)
            if not push: break
            bvs = BVHTree.FromPolygons(np.array([v.co[:] for v in o.data.vertices]).tolist(), OWN_POLYS)
            for bi, dd in push.items():
                l_, n_, _, _ = bvs.find_nearest(Vector(Pg[bi])); Pg[bi] = Pg[bi] + np.array(n_) * dd
            Pg[:, 2] = np.maximum(Pg[:, 2], ZM + 0.0014)
            for v, c_ in zip(g_.data.vertices, Pg): v.co = c_
            g_.data.update(); nrep += len(push)
        out[g_.name] = nrep
    return out
print("ДОВОДКА ОДЕЖДЫ: поправлено вершин", repair())
Pb = P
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
    # --- доля лица (брови — подбородок), закрытая волосами: вид по направлению взгляда и сбоку
    hm_.calc_loop_triangles(); HV = np.array([v.co[:] for v in hm_.vertices]); HT = np.array([t.vertices[:] for t in hm_.loop_triangles]); uvd = hm_.uv_layers[0].data; HUV = np.array([[uvd[l].uv[:] for l in t.loops] for t in hm_.loop_triangles])
    bvhair = BVHTree.FromPolygons(HV.tolist(), HT.tolist()); THh, TWh = ATEX.shape
    def opaque_hit(p_, d_):
        org = Vector(p_) + Vector(d_) * 0.0005
        for _ in range(8):
            h_ = bvhair.ray_cast(org, Vector(d_), 1.0)
            if h_[0] is None: return False
            t_ = HT[h_[2]]; A_, B_, C_ = HV[t_]; v0, v1, v2 = B_ - A_, C_ - A_, np.array(h_[0]) - A_; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01
            bb = (d11 * d20 - d01 * d21) / den; cc = (d00 * d21 - d01 * d20) / den; uv = HUV[h_[2]][0] * (1 - bb - cc) + HUV[h_[2]][1] * bb + HUV[h_[2]][2] * cc
            if ATEX[int(np.clip(uv[1], 0, 0.9999) * THh), int((uv[0] % 1.0) * TWh)] > 0.5: return True
            org = h_[0] + Vector(d_) * 0.0003
        return False
    _mask(False); Vf_, Tf_, Nf_ = ev_mesh(o); _mask(True); nnf = NN_FULL
    zbrow = float(P478[[105, 334], 2].mean()); zchin = float(P478[152, 2]); facev = np.array([(co[k][1] < Y_EAR and oval.contains_point((co[k][0], co[k][2])) and zchin - 0.002 <= co[k][2] <= zbrow + 0.004 and B.head[k] and ear_w[k] < 0.3) for k in nnf])
    fwd_face = head_T[0] @ np.array([0.0, -1.0, 0.0]); FACECOV = {}
    for nmv, dv in (("по взгляду", fwd_face), ("сбоку слева", np.array([1.0, 0, 0])), ("сбоку справа", np.array([-1.0, 0, 0]))):
        idx = np.nonzero(facev & (Nf_ @ np.array(dv) > 0.05))[0]; cov = sum(opaque_hit(Vf_[k], dv) for k in idx); FACECOV[nmv] = (cov, len(idx))
    print("ВОЛОСЫ: " + "; ".join("%s: %s" % (k_, (("%.2f" % v_) if isinstance(v_, float) else str(v_))) for k_, v_ in hinfo.items() if isinstance(v_, (int, float, list))))
    for k_, (c_, t_) in FACECOV.items(): print("   лицо (брови — подбородок) закрыто волосами, вид %-12s %5.1f %% (%d из %d точек)" % (k_ + ":", 100.0 * c_ / max(t_, 1), c_, t_))
# ================= КОНТРОЛЬ ПОЗЫ (сглаженные сетки)
zn, Vs, Ts, nn = zones()
def setgap(ma, mb, cen=None, rex=0.0):
    """Наименьшее знаковое расстояние точек части A до поверхности части B (плюс — снаружи), мм; точки ближе rex к cen (общий сустав) не учитываются."""
    Tb = Ts[mb[nn][Ts].all(1)]; bv = BVHTree.FromPolygons(Vs.tolist(), Tb.tolist()); dm = 1e9; Q_ = Vs[ma[nn]]
    if cen is not None: Q_ = Q_[np.linalg.norm(Q_ - cen, axis=1) > rex]
    for q in Q_:
        l_, nr_, _, d_ = bv.find_nearest(Vector(q), 0.05)
        if l_ is not None: dm = min(dm, (Vector(q) - l_).dot(nr_))
    return dm * 1e3
armm = {sd: ARMS[sd].arm for sd in "LR"}; thighm = {sd: (sum(W[:, ix[k]] for k in rig.names if k.startswith("thigh." + sd)) > 0.5) for sd in "LR"}; calfm = {sd: (sum(W[:, ix[k]] for k in rig.names if k.startswith("shin." + sd)) > 0.5) for sd in "LR"}
trunkm = B.trunk.copy()
print("\nКОНТРОЛЬ ПОЗЫ (сглаженные сетки; зазор / заглубление, мм):")
rows_ = [("ладонь L — коврик", zn["ладонь L"] * 1e3), ("ладонь R — коврик", zn["ладонь R"] * 1e3), ("пальцы L — коврик", zn["пальцы L"] * 1e3), ("пальцы R — коврик", zn["пальцы R"] * 1e3), ("кисть L (нижняя точка) — коврик", zn["кисть L"] * 1e3), ("кисть R (нижняя точка) — коврик", zn["кисть R"] * 1e3),
         ("колени/голени (кожа; между ними ткань) — коврик", zn["колени/голени (кожа под тканью)"] * 1e3), ("ткань легинсов — коврик", zn["ткань: leggings"] * 1e3), ("стопы (тыльная сторона) — коврик", zn["стопы"] * 1e3)]
# объёмы конечностей — капсулы вдоль кости с профилем радиуса исходной стойки (90-й перцентиль по 24 слоям): точка другой части внутри капсулы — проникновение
def capsule(bone, mask):
    a0_ = rig.B[bone][1]; ax_ = rig.axis[bone]; L_ = float(np.linalg.norm(rig.tail[bone] - a0_)); d_ = co[mask] - a0_; t_ = d_ @ ax_ / L_; r_ = np.linalg.norm(d_ - np.outer(d_ @ ax_, ax_), axis=1)
    prof = np.array([np.percentile(r_[(t_ >= k / 24) & (t_ < (k + 1) / 24)], 90) if ((t_ >= k / 24) & (t_ < (k + 1) / 24)).sum() > 3 else np.nan for k in range(24)]); ok_ = ~np.isnan(prof); prof = np.interp(np.arange(24), np.nonzero(ok_)[0], prof[ok_])
    return bone, L_, prof
def capgap(pts_mask, cap):
    bone, L_, prof = cap; Rg, hg = G[bone]; ax_ = Rg @ rig.axis[bone]; Q_ = Vs[pts_mask[nn]]; d_ = Q_ - hg; t_ = d_ @ ax_ / L_; inb = (t_ > 0.30) & (t_ < 0.95)          # без зон суставов (подмышка, пах, подколенная складка)
    if not inb.any(): return float("nan")
    r_ = np.linalg.norm(d_[inb] - np.outer(d_[inb] @ ax_, ax_), axis=1); rp = np.interp(t_[inb] * 24 - 0.5, np.arange(24), prof); return float((r_ - rp).min() * 1e3)
for sd in "LR":
    capA = capsule("upper_arm." + sd, ARMS[sd].upper); capF = capsule("forearm." + sd, ARMS[sd].fore); capT = capsule("thigh." + sd, thighm[sd]); capC = capsule("shin." + sd, calfm[sd])
    rows_ += [("корпус — плечо %s (объём руки)" % sd, capgap(trunkm, capA)), ("корпус — предплечье %s" % sd, capgap(trunkm, capF)), ("голень %s — бедро %s (объём бедра)" % (sd, sd), capgap(calfm[sd], capT)), ("бедро %s — голень %s (объём голени)" % (sd, sd), capgap(thighm[sd], capC))]
    osd = "R" if sd == "L" else "L"; rows_ += [("бедро %s — бедро %s" % (osd, sd), capgap(thighm[osd], capT)), ("рука %s — рука %s" % (osd, sd), capgap(ARMS[osd].arm, capA))]
rows_ = [(a_, b_ if b_ < 1e8 else float("nan")) for a_, b_ in rows_]
for nm_, v_ in rows_: print("   %-52s %+7.2f / %.2f" % (nm_, v_, max(0.0, -v_)))
if hinfo is not None: hb_ = hinfo; print("   %-52s %+7.2f (точек под поверхностью %d)" % ("волосы — тело", hb_["min_gap_body_mm"], hb_["under_body"]))
Vv, Tv, Nv = ev_mesh(o); own_v = ~((B.w_hand > 0.5) | (B.w_fore > 0.5) | (B.w_head > 0.5))[NN_MASK]; bvis = BVHTree.FromPolygons(Vv.tolist(), Tv[own_v[Tv].all(1)].tolist())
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
    print("   одежда %-9s: точек ткани под видимой кожей %d; видимой кожи сквозь ткань %d" % (g_.name, under, poke))
def gir(names, bone, fr):
    sel = (sum(W[:, ix[k]] for k in names) > 0.5)[NN_FULL]; a0_ = rig.B[bone][1]; b0_ = rig.tail[bone]; c0 = a0_ + (b0_ - a0_) * fr; g0 = PF.girth(VS_REST[sel], c0, b0_ - a0_, 0.006)
    Rg, hg = G[bone]; c1 = Rg @ (c0 - a0_) + hg; g1 = PF.girth(Vs[sel], c1, Rg @ (b0_ - a0_), 0.006); return g0, g1
print("ОБХВАТЫ по сглаженной сетке, мм (исходная → поза, изменение):")
for nm_, names, bone, fr in (("плечо у плечевого сустава (12 %)", ("upper_arm.L#1", "upper_arm.L"), "upper_arm.L", 0.12), ("плечо над локтем (85 %)", ("upper_arm.L#1", "upper_arm.L"), "upper_arm.L", 0.85), ("предплечье под локтем (12 %)", ("forearm.L#1", "forearm.L#2"), "forearm.L", 0.12),
                             ("запястье (предплечье, 92 %)", ("forearm.L#1", "forearm.L#2"), "forearm.L", 0.92), ("бедро над коленом (88 %)", ("thigh.L#1", "thigh.L"), "thigh.L", 0.88), ("голень под коленом (12 %)", ("shin.L",), "shin.L", 0.12), ("голень над лодыжкой (88 %)", ("shin.L",), "shin.L", 0.88)):
    g0, g1 = gir(names, bone, fr); print("   %-34s %6.1f → %6.1f  (%+.1f %%)" % (nm_, g0 * 1e3, g1 * 1e3, 100 * (g1 / g0 - 1)))
print("УГЛЫ:"); [print("   %s: %s" % (k_, ("%.1f" % v_) if not isinstance(v_, tuple) else "(%+.0f, %+.0f)" % v_)) for k_, v_ in angles(G).items()]
print("   корпус: наклон корня %.1f°, поясница (разгибание) %.0f° + %.0f°, грудной %+.0f°, шея %+.0f°/%+.0f°, голова %+.0f°; голени подняты на %.1f°, стопы к коврику %.1f°; плечо повёрнуто внутрь %.0f°" % (x[0], L1, L2, T3, N4, N5, H6, x[2], x[3], TWIST))
for sd in "LR": print("   кисть %s: пальцы %+.0f°, большой палец %+.0f°; пронация %+.0f°" % (sd, math.degrees(HADJ[sd][3]), math.degrees(HADJ[sd][4]), build(x)[3][sd][0]))
np.savez(S + "reom/P6_pose.npz", troot=troot, x=x, head_R=head_T[0], head_t=head_T[1], Pb=P, **{"pose_" + k: v for k, v in p_final.items()})
bpy.ops.wm.save_as_mainfile(filepath=a[1]); print("POSE_SAVED")
