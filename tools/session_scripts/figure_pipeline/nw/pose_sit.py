"""Поза: сидит нога на ногу в офисном кресле. python pose_sit.py -- src_168.blend dst.blend
Скелетная деформация по группам вершин (бедро, голень, стопа, плечо, предплечье, кисть); обувь, ногти — вместе с костями; кресло строится под фигуру."""
import bpy, bmesh, json, math, sys, os, numpy as np
from mathutils import Vector
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
a = sys.argv[sys.argv.index("--") + 1:]; src, dst = a[0], a[1]
J = {k: np.array(v, float) for k, v in json.load(open(S + "nw/J.json")).items()}
NI = json.load(open(S + "nw/nails.json"))
bpy.ops.wm.open_mainfile(filepath=S + src)
root = bpy.data.objects["Figure"]; k = root.scale[0]
body = bpy.data.objects["mh_body"]; me = body.data; N = len(me.vertices)
def sm(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def nrm(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def rot_between(u, v):
    u = nrm(u); v = nrm(v); c = float(u @ v); ax = np.cross(u, v); s_ = np.linalg.norm(ax)
    if s_ < 1e-9: return np.eye(3)
    ax /= s_; K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + s_ * K + (1 - c) * K @ K
def rot_axis(ax, ang):
    ax = nrm(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K
class X:                                             # p -> R p + t
    def __init__(s, R=np.eye(3), t=np.zeros(3)): s.R = R; s.t = t
    def __call__(s, P): return P @ s.R.T + s.t
    def pt(s, p): return s.R @ p + s.t
    @staticmethod
    def about(c, R): return X(R, c - R @ c)
    def then(s, o): return X(o.R @ s.R, o.R @ s.t + o.t)      # сначала self, потом o
W = {g.name: np.zeros(N) for g in body.vertex_groups}; gn = {g.index: g.name for g in body.vertex_groups}
for v in me.vertices:
    for g in v.groups: W[gn[g.group]][v.index] = g.weight
BONES = [n for n in W if not n.startswith("soft_") and n not in ("eyes", "jaw")]
tot = np.maximum(sum(W[n] for n in BONES), 1e-6)
FING = ["index", "middle", "ring", "pinky", "thumb"]
TR = {}
P0 = np.array([d.co[:] for d in me.shape_keys.key_blocks[0].data]) if me.shape_keys else np.array([v.co[:] for v in me.vertices])
# ---------------- ноги
hipL, kneeL, ankL = J["l-upper-leg"], J["l-knee"], J["l-ankle"]; hipR, kneeR, ankR = J["r-upper-leg"], J["r-knee"], J["r-ankle"]
Lth = np.linalg.norm(kneeL - hipL)
def leg(sd, hip, knee, ank, dT, dS, dF, twist=0.0, shift=np.zeros(3)):
    R1 = rot_between(knee - hip, dT); T1 = X.about(hip, R1); T1 = X(T1.R, T1.t + shift)
    k2 = T1.pt(knee); R2 = rot_between(R1 @ (ank - knee), dS)
    if twist: R2 = rot_axis(dS, twist) @ R2
    T2 = T1.then(X.about(k2, R2)); a2 = T2.pt(ank)
    f0 = J[sd + "-foot-2"] - ank; R3 = rot_between(T2.R @ f0, dF); T3 = T2.then(X.about(a2, R3))
    return T1, T2, T3, k2, a2
dTL = nrm([-0.03, -1.0, -0.03]); T1L, T2L, T3L, KL, AL = leg("l", hipL, kneeL, ankL, dTL, nrm([0.02, -0.10, -1.0]), nrm([0.16, -1.0, -0.04]))
# правая нога сверху: положение колена и голени подбирается так, чтобы нога лежала на левой, а не проходила сквозь неё
from mathutils.bvhtree import BVHTree
def right_leg(kz, al, be, hs=0.045):
    # таз слегка разворачивается (правый тазобедренный сустав уходит вперёд на hs), колено ложится над левым коленом
    hp = hipR + np.array([0, -hs, 0]); dx_ = (KL[0] - 0.030) - hp[0]; dz_ = (KL[2] + kz) - hp[2]; KR_t = hp + np.array([dx_, -math.sqrt(max(Lth * Lth - dx_ * dx_ - dz_ * dz_, 1e-4)), dz_])
    dS = nrm([math.sin(be), -math.sin(al), -math.cos(al)])
    g_ = np.array([0.25, -1.0, 0.15]); g_ = nrm(g_ - (g_ @ dS) * dS); dF = math.cos(math.radians(62)) * dS + math.sin(math.radians(62)) * g_
    return leg("r", hipR, kneeR, ankR, KR_t - hp, dS, dF, twist=math.radians(float(os.environ.get("SIT_TW", 12))), shift=np.array([0, -hs, 0]))
# ---------------- контакт: расстояние до поверхности со знаком (минус — внутри)
ARMG = [n for n in W if n.split(".")[0] in ("upperarm", "forearm", "hand") or n[:-3] in FING or n.split(".")[0][:-1] in FING]
w_arm = sum(W[n] for n in ARMG) / tot
def skin_with(P, TRd):
    out = P.copy()
    for n, T in TRd.items():
        if n in W: out += (W[n] / tot)[:, None] * (T(P) - P)
    for sd, T in (("L", T1L), ("R", T1R)):                                               # ягодицы частично идут за бедром
        if "soft_glute." + sd in W: out += (GL * W["soft_glute." + sd] * (1 - sum(W[n] for n in TRd if n in W) / tot).clip(0, 1))[:, None] * (T(P) - P)
    return out
GL = float(os.environ.get("SIT_GL", 0.30))
POLY = [tuple(p.vertices) for p in me.polygons]
BFLAG = {}
def bvh_of(Pp, vmask):
    fs = [f for f in POLY if all(vmask[i] for i in f)]; ec = {}
    for f in fs:
        for a_, b_ in zip(f, f[1:] + f[:1]): e_ = (min(a_, b_), max(a_, b_)); ec[e_] = ec.get(e_, 0) + 1
    bvs = set()
    for (a_, b_), c_ in ec.items():
        if c_ == 1: bvs.add(a_); bvs.add(b_)
    bv = BVHTree.FromPolygons([tuple(v) for v in Pp], fs); BFLAG[id(bv)] = np.array([any(i in bvs for i in f) for f in fs]); return bv
DMAX = 0.07
def sdist(bv, pts):                                   # у открытого края поверхности и далеко от неё знак не определяется — считается «снаружи»
    out = np.empty(len(pts)); nn = np.zeros((len(pts), 3)); fl = BFLAG[id(bv)]
    for i, p in enumerate(pts):
        loc, nrm_, fi, d = bv.find_nearest(Vector(p))
        if loc is None: out[i] = 1.0; continue
        s_ = float((Vector(p) - loc) @ nrm_); out[i] = d if (s_ >= 0 or d > DMAX or fl[fi]) else -d; nn[i] = nrm_[:]
    return out, nn
# ---------------- ноги: верхняя нога лежит на нижней без взаимного проникновения (мягкие ткани сплющиваются в зоне контакта)
wL = (W["thigh.L"] + W["shin.L"]) / tot; wR = (W["thigh.R"] + W["shin.R"]) / tot
TRL = {"thigh.L": T1L, "shin.L": T2L, "foot.L": T3L, "toe.L": T3L}
T1R = T1L; PLL = skin_with(P0, TRL); BVL = bvh_of(PLL, wL > 0.5)
iR = np.where((W["shin.R"] / tot > 0.5) | ((W["thigh.R"] / tot > 0.5) & (((P0 - hipR) @ nrm(kneeR - hipR)) > 0.80 * np.linalg.norm(kneeR - hipR))))[0]
_shP = np.array([v.co[:] for v in bpy.data.objects["shoes"].data.vertices]); _shR = _shP[_shP[:, 0] < 0][::4]
DMAX = 0.16; bestL = None
for kz, hs_ in ((0.140, 0.045), (0.155, 0.045), (0.170, 0.045), (0.155, 0.06), (0.170, 0.06), (0.185, 0.06)):
    for al in np.radians(np.arange(14, 66, 4.0)):
        for be in np.radians(np.arange(-6, 40, 5.0)):
            T1R, T2R, T3R, KR, AR = right_leg(kz, al, be, hs_); TRr = dict(TRL); TRr.update({"thigh.R": T1R, "shin.R": T2R, "foot.R": T3R, "toe.R": T3R})
            Pp = skin_with(P0, TRr); dep = max(0.0, -float(sdist(BVL, Pp[iR])[0].min()))
            wf_ = (1 - sm((_shR[:, 2] - (ankL[2] + 0.015)) / 0.06))[:, None]; depb = max(0.0, -float(sdist(BVL, wf_ * T3R(_shR) + (1 - wf_) * T2R(_shR))[0].min()))
            cost = al + 0.7 * abs(be) + 3.0 * (kz - 0.14) + 60.0 * max(0.0, dep - 0.018) + 200.0 * depb
            if bestL is None or cost < bestL[0]: bestL = (cost, kz, al, be, dep, depb, hs_)
cost, kz, al, be, dep, depb, hs_ = bestL; T1R, T2R, T3R, KR, AR = right_leg(kz, al, be, hs_); DMAX = 0.07
print("right leg: hip forward %.3f," % hs_, "knee lift %.3f, shin forward %.0f deg, sideways %.0f deg; soft-tissue overlap before contact %.1f mm, boot %.1f mm" % (kz, math.degrees(al), math.degrees(be), 1000 * dep, 1000 * depb))
print("knees L", KL.round(3), "R", KR.round(3), "ankles L", AL.round(3), "R", AR.round(3))
for sd, T1, T2, T3 in (("L", T1L, T2L, T3L), ("R", T1R, T2R, T3R)):
    TR["thigh." + sd] = T1; TR["shin." + sd] = T2; TR["foot." + sd] = T3; TR["toe." + sd] = T3
PL = skin_with(P0, TR); DISP = np.zeros((N, 3))
for it, (wa_, wb_, frac) in enumerate([(wR, wL, 0.5)] + [(wL, wR, 1.0), (wR, wL, 1.0)] * 7):
    PLd = PL + DISP; bv = bvh_of(PLd, wb_ > 0.5); ia = np.where(wa_ > 0.5)[0]; sd_, nn_ = sdist(bv, PLd[ia]); ins = sd_ < 0.0006
    if it == 0: print("leg-leg: verts inside %d, max depth %.1f mm" % (int((sd_ < 0).sum()), 1000 * max(0.0, -sd_.min())))
    DISP[ia[ins]] += nn_[ins] * ((0.0008 - sd_[ins]) * frac)[:, None]
bv = bvh_of(PL + DISP, wL > 0.5); sd_, _ = sdist(bv, (PL + DISP)[wR > 0.5]); print("leg-leg after contact: max depth %.2f mm" % (1000 * max(0.0, -sd_.min())))
OBP = PL + DISP; OBS = bvh_of(OBP, w_arm < 0.05)                                           # препятствие для рук: туловище и ноги
# ---------------- руки: кисти лежат на верхней ноге, ладонью на поверхности, пальцы облегают её
def cen(w_): return (P0 * w_[:, None]).sum(0) / max(w_.sum(), 1e-9)
def arm(sd, s_along, side_off):
    SD_ = "L" if sd == "l" else "R"; sg = 1.0 if sd == "l" else -1.0
    wu, wf_, wh = W["upperarm." + SD_] / tot, W["forearm." + SD_] / tot, W["hand." + SD_] / tot
    wfin = sum(W["%s%d.%s" % (f_, i_, SD_)] for f_ in FING for i_ in (1, 2, 3)) / tot
    wt_ = np.clip(1 - wu - wf_ - wh - wfin, 0, 1)
    sh = cen(wu * wt_); el = cen(wu * wf_); wr = cen(wf_ * wh); kn = cen(sum(W["%s1.%s" % (f_, SD_)] for f_ in FING[:4]) / tot)
    L1 = np.linalg.norm(el - sh); L2 = np.linalg.norm(wr - el); h0 = kn - wr; Lh = np.linalg.norm(h0); d0 = nrm(np.array(NI[SD_]["d"]))
    iUA = np.where((wu > 0.8) & (((P0 - sh) @ nrm(el - sh)) > 0.40 * L1))[0]; iFA = np.where(wf_ > 0.5)[0]; iHA = np.where(wh > 0.5)[0]
    hth = 0.5 * float(np.ptp(P0[iHA] @ d0))
    # точка опоры на бедре
    ax0 = KR - hipR
    while True:
        C0 = hipR + s_along * ax0 + np.array([side_off, 0, 0]); hit = OBS.ray_cast(Vector(C0 + np.array([0, 0, 0.20])), Vector((0, 0, -1)))
        C = np.array(hit[0][:]); n = nrm(np.array(hit[1][:])); n = n if n[2] > 0 else -n
        if np.linalg.norm(C + n * 0.03 - sh) <= 0.90 * (L1 + L2) + 0.5 * Lh or s_along < 0.25: break
        s_along -= 0.02
    def solve(lift, psi, hd):
        Wt = C + n * (hth + lift) - hd * (0.55 * Lh); dv = Wt - sh; d = np.linalg.norm(dv)
        if d > 0.985 * (L1 + L2): dv *= 0.985 * (L1 + L2) / d; d = np.linalg.norm(dv); Wt = sh + dv
        u = dv / d; a_ = (L1 * L1 - L2 * L2 + d * d) / (2 * d); h_ = math.sqrt(max(L1 * L1 - a_ * a_, 0.0))
        hint = np.array([sg * 0.75, 0.40, -0.55]); pv = hint - (hint @ u) * u; pv = rot_axis(u, -sg * psi) @ nrm(pv)
        e2 = sh + a_ * u + h_ * pv
        R1 = rot_between(el - sh, e2 - sh); T1 = X.about(sh, R1); dFo = nrm(Wt - e2); R2 = rot_between(R1 @ (wr - el), dFo)
        d1 = R2 @ R1 @ d0; pa = d1 - (d1 @ dFo) * dFo; pb = n - (n @ dFo) * dFo
        ang = math.atan2(float(np.cross(pa, pb) @ dFo), float(pa @ pb)); TWM = math.radians(float(os.environ.get("SIT_PRON", 95))); ang = max(-TWM, min(TWM, ang))
        R2 = rot_axis(dFo, ang) @ R2; T2 = T1.then(X.about(e2, R2)); return T1, T2, e2, T2.pt(wr), ang
    def hand_T(T2, w2, hd, phi):
        fc = nrm(T2.R @ h0); Ra = rot_between(fc, hd); dc = Ra @ (T2.R @ d0); pa = dc - (dc @ hd) * hd; pb = n - (n @ hd) * hd
        rl = math.atan2(float(np.cross(pa, pb) @ hd), float(pa @ pb)); rl = max(-0.6, min(0.6, rl)); Ra = rot_axis(hd, rl) @ Ra
        dn = Ra @ (T2.R @ d0); Rp = rot_axis(np.cross(dn, hd), phi)
        return T2.then(X.about(w2, Rp @ Ra))
    def clr(T, idx):
        if len(idx) == 0: return 1.0
        return float(sdist(OBS, T(P0[idx]))[0].min())
    hd = nrm((C - sh) - ((C - sh) @ n) * n); best = None
    for lift in np.arange(0.0, 0.10, 0.004):
        for psi in np.radians([0, 12, -12, 24, -24, 36, -36, 48, 60, 72]):
            T1, T2, e2, w2, ang = solve(lift, psi, hd); hd2 = nrm((C - e2) - ((C - e2) @ n) * n); T1, T2, e2, w2, ang = solve(lift, psi, hd2)
            c_ = min(clr(T1, iUA), clr(T2, iFA))
            if best is None or c_ > best[0]: best = (c_, lift, psi, T1, T2, e2, w2, ang, hd2)
            if c_ >= 0.0010: break
        if best[0] >= 0.0010: break
    c_, lift, psi, T1, T2, e2, w2, ang, hd = best
    for nm_, T_, ix_ in (("upper", T1, iUA), ("fore", T2, iFA)):
        pp_ = T_(P0[ix_]); s_ = sdist(OBS, pp_)[0]; j_ = int(np.argmin(s_)); print("   ", sd, nm_, "min %.1f mm at" % (1000 * s_[j_]), pp_[j_].round(3), "| shoulder", sh.round(3), "elbow", e2.round(3), "wrist", w2.round(3), "C", C.round(3), "n", n.round(2))
    # кисть: сгибается в запястье до касания ладонью
    phi = math.radians(-25); T3 = hand_T(T2, w2, hd, phi)
    for ph in np.radians(np.arange(-25, 46, 1.0)):
        Tt = hand_T(T2, w2, hd, ph)
        if clr(Tt, iHA) < 0.0008: break
        phi = ph; T3 = Tt
    out = {"upperarm." + SD_: T1, "forearm." + SD_: T2, "hand." + SD_: T3}; rep = []
    # пальцы: каждая фаланга сгибается до касания поверхности (или до расслабленного положения, если под ней пусто)
    for f_ in FING:
        g = ["%s%d.%s" % (f_, i_, SD_) for i_ in (1, 2, 3)]; ws = [W[x_] / tot for x_ in g]; idx = [np.where(w_ > 0.5)[0] for w_ in ws]
        js = [cen(wh * ws[0]) if (wh * ws[0]).sum() > 1e-6 else cen(ws[0]), cen(ws[0] * ws[1]), cen(ws[1] * ws[2])]
        f0 = nrm(cen(ws[2]) - js[0]); df = nrm(np.array(NI[SD_][f_]["d"])); axf = nrm(np.cross(df, f0))
        lim = [(-12, 34), (-4, 40), (0, 24)] if f_ != "thumb" else [(-14, 16), (-4, 22), (0, 16)]; angs = [0.0, 0.0, 0.0]
        def chain(a3):
            Xs = [X.about(js[i_], rot_axis(axf, math.radians(a3[i_]))) for i_ in range(3)]
            return [Xs[0].then(T3), Xs[1].then(Xs[0]).then(T3), Xs[2].then(Xs[1]).then(Xs[0]).then(T3)]
        def cl_from(a3, i0):
            Ts = chain(a3); return min(clr(Ts[i_], idx[i_]) for i_ in range(i0, 3))
        if f_ == "thumb":                                                                  # большой палец: сгиб и отведение в основании
            axb = nrm(np.cross(axf, f0)); axh = nrm(h0); bt = None
            for fa in range(-24, 25, 8):
                for ab in range(-40, 41, 8):
                    for rl_ in (-16, -8, 0, 8, 16):                                      # отведение + подъём большого пальца вокруг оси кисти
                        Xt = X.about(js[0], rot_axis(axh, math.radians(rl_)) @ rot_axis(axb, math.radians(ab)) @ rot_axis(axf, math.radians(fa))).then(T3)
                        c2 = min(clr(Xt, idx[i_]) for i_ in range(3)); cst = abs(fa) + 1.3 * abs(ab) + 1.5 * abs(rl_) + 3500.0 * max(0.0, 0.0007 - c2)
                        if bt is None or cst < bt[0]: bt = (cst, fa, (ab, rl_), Xt, c2)
            for i_ in range(3): out[g[i_]] = bt[3]
            rep.append("thumb flex %d abd/lift %s cl %.1f" % (bt[1], bt[2], 1000 * bt[4])); continue
        for i_ in range(3):
            lo, hi = lim[i_]; ok = None
            for a_ in np.arange(lo, hi + 0.5, 1.0):
                tr_ = list(angs); tr_[i_] = float(a_)
                if cl_from(tr_, i_) >= 0.0007: ok = float(a_)
                elif ok is not None: break
            angs[i_] = ok if ok is not None else float(lo)
        Ts = chain(angs); rep.append("%s %s cl %.1f" % (f_, [int(a_) for a_ in angs], 1000 * cl_from(angs, 0)))
        for i_ in range(3): out[g[i_]] = Ts[i_]
    print("arm %s: s %.2f, lift %.0f mm, swivel %.0f, pron %.0f, wrist flex %.0f, clearance arm %.1f mm, hand %.1f mm | %s" % (sd, s_along, 1000 * lift, math.degrees(psi), math.degrees(ang), math.degrees(phi), 1000 * c_, 1000 * clr(T3, iHA), "; ".join(rep)))
    return out
def arm_on_rest(sd, abd):
    SD_ = "L" if sd == "l" else "R"; sg = 1.0 if sd == "l" else -1.0
    wu, wf_, wh = W["upperarm." + SD_] / tot, W["forearm." + SD_] / tot, W["hand." + SD_] / tot
    wfin = sum(W["%s%d.%s" % (f_, i_, SD_)] for f_ in FING for i_ in (1, 2, 3)) / tot; wt_ = np.clip(1 - wu - wf_ - wh - wfin, 0, 1)
    sh = cen(wu * wt_); el = cen(wu * wf_); wr = cen(wf_ * wh); kn = cen(sum(W["%s1.%s" % (f_, SD_)] for f_ in FING[:4]) / tot)
    L1 = np.linalg.norm(el - sh); L2 = np.linalg.norm(wr - el); h0 = kn - wr; d0 = nrm(np.array(NI[SD_]["d"]))
    iU = np.where(wu > 0.5)[0]; iFA = np.where(wf_ > 0.5)[0]; iHA = np.where(wh + wfin > 0.5)[0]
    dU = nrm([sg * abd, -0.14, -0.96]); R1 = rot_between(el - sh, dU); T1 = X.about(sh, R1); e2 = T1.pt(el); tilt = -0.02
    for it in range(5):
        dFo = nrm([0.0, -1.0, tilt]); R2 = rot_between(R1 @ (wr - el), dFo); up = nrm([sg * 0.45, 0.0, 0.9])
        d1 = R2 @ R1 @ d0; pa = d1 - (d1 @ dFo) * dFo; pb = up - (up @ dFo) * dFo; ang = math.atan2(float(np.cross(pa, pb) @ dFo), float(pa @ pb)); ang = max(-1.66, min(1.66, ang))
        R2 = rot_axis(dFo, ang) @ R2; T2 = T1.then(X.about(e2, R2)); w2 = T2.pt(wr)
        Pf = T2(P0[iFA]); al_ = (Pf - e2) @ dFo; zp_ = float(Pf[al_ < 0.35 * L2][:, 2].min()); zd_ = float(Pf[(al_ > 0.55 * L2) & (al_ < 0.85 * L2)][:, 2].min()); tilt += (zp_ - zd_) / (0.45 * L2)
    hd = nrm(dFo + np.array([0, 0, -0.08])); fc = nrm(T2.R @ h0); Ra = rot_between(fc, hd); dn = Ra @ (T2.R @ d0)
    T3 = T2.then(X.about(w2, rot_axis(np.cross(dn, hd), math.radians(16)) @ Ra))
    out = {"upperarm." + SD_: T1, "forearm." + SD_: T2, "hand." + SD_: T3}
    for f_ in FING:
        g = ["%s%d.%s" % (f_, i_, SD_) for i_ in (1, 2, 3)]; ws = [W[x_] / tot for x_ in g]
        js = [cen(wh * ws[0]) if (wh * ws[0]).sum() > 1e-6 else cen(ws[0]), cen(ws[0] * ws[1]), cen(ws[1] * ws[2])]
        f0 = nrm(cen(ws[2]) - js[0]); df = nrm(np.array(NI[SD_][f_]["d"])); axf = nrm(np.cross(df, f0))
        a3 = {"index": (14, 20, 10), "middle": (20, 24, 12), "ring": (24, 26, 12), "pinky": (27, 26, 12), "thumb": (4, 8, 6)}[f_]
        Xs = [X.about(js[i_], rot_axis(axf, math.radians(a3[i_]))) for i_ in range(3)]
        out[g[0]] = Xs[0].then(T3); out[g[1]] = Xs[1].then(Xs[0]).then(T3); out[g[2]] = Xs[2].then(Xs[1]).then(Xs[0]).then(T3)
    # подлокотник — точно под предплечьем
    yb = float(e2[1]) + 0.040; yf = float(w2[1]) + 0.025; px = float(0.5 * (e2[0] + w2[0])); allp = np.vstack([T1(P0[iU]), T2(P0[iFA]), T3(P0[iHA])])
    m_ = (allp[:, 1] < yb) & (allp[:, 1] > yf) & (np.abs(allp[:, 0] - px) < 0.05); zt = float(allp[m_][:, 2].min()) - 0.0008
    s_ = sdist(OBS, np.vstack([T1(P0[iU][((P0[iU] - sh) @ nrm(el - sh)) > 0.4 * L1]), T2(P0[iFA]), T3(P0[iHA])]))[0]
    bm_ = (w_arm < 0.05) & (OBP[:, 1] > yf - 0.01) & (OBP[:, 1] < yb + 0.01) & (OBP[:, 2] > zt - PADT - 0.01) & (OBP[:, 2] < zt + 0.01); bx = float(np.abs(OBP[bm_, 0]).max()) if bm_.any() else 0.0
    gap = (abs(px) - PADW / 2) - bx
    print("arm %s on armrest (abd %.2f): elbow %s wrist %s, pad top z %.3f, clearance to body %.1f mm, pad-to-body gap %.1f mm, forearm tilt %.3f, pron %.0f" % (sd, abd, e2.round(3), w2.round(3), zt, 1000 * s_.min(), 1000 * gap, tilt, math.degrees(ang)))
    return out, (px, yf, yb, zt), float(s_.min()), gap
PADW = 0.086; PADT = 0.034
for abd in np.arange(0.22, 0.62, 0.03):
    TRA, PAD, c_, gap = arm_on_rest("r", float(abd))
    if c_ >= 0.001 and gap >= 0.006: break
TR.update(TRA)
def box_vf(x0, x1, y0, y1, z0, z1):
    return [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
_fs = [f for f in POLY if all(w_arm[i] < 0.05 for i in f)]; _ec = {}
for f in _fs:
    for a_, b_ in zip(f, f[1:] + f[:1]): e_ = (min(a_, b_), max(a_, b_)); _ec[e_] = _ec.get(e_, 0) + 1
_bv = set(i for e_, c_ in _ec.items() if c_ == 1 for i in e_); _fl = [any(i in _bv for i in f) for f in _fs]; _vs = [tuple(v) for v in OBP]
for sgx in (1, -1):
    bvs_, bfs_ = box_vf(sgx * PAD[0] - PADW / 2, sgx * PAD[0] + PADW / 2, PAD[1], PAD[2], PAD[3] - PADT, PAD[3]); b0 = len(_vs); _vs += bvs_; _fs += [tuple(b0 + i for i in f) for f in bfs_]; _fl += [False] * 6
OBS_B = OBS; OBS = BVHTree.FromPolygons(_vs, _fs); BFLAG[id(OBS)] = np.array(_fl)                # тело + оба подлокотника
_pm = (w_arm < 0.05) & (np.abs(np.abs(OBP[:, 0]) - abs(PAD[0])) < PADW / 2) & (OBP[:, 1] > PAD[1]) & (OBP[:, 1] < PAD[2]) & (OBP[:, 2] > PAD[3] - PADT) & (OBP[:, 2] < PAD[3])
print("body verts inside armrest pads:", int(_pm.sum()))
SL = float(os.environ.get("SIT_SL", 0.80))
TR.update(arm("l", SL, 0.012))
Q0 = skin_with(P0, TR) + DISP
ia = np.where(w_arm > 0.5)[0]; sd_, nn_ = sdist(OBS, Q0[ia]); ins = sd_ < 0.0005
print("arms vs body after pose: verts inside %d, max depth %.2f mm -> pushed out" % (int((sd_ < 0).sum()), 1000 * max(0.0, -sd_.min())))
DISP[ia[ins]] += nn_[ins] * (0.0008 - sd_[ins])[:, None]
# рука об руку
for a_, b_ in (("L", "R"), ("R", "L")):
    wa_ = sum(W[n] for n in ARMG if n.endswith(a_)) / tot; wb_ = sum(W[n] for n in ARMG if n.endswith(b_)) / tot
    Qc = skin_with(P0, TR) + DISP; bv = bvh_of(Qc, wb_ > 0.5); ia = np.where(wa_ > 0.5)[0]; sd_, nn_ = sdist(bv, Qc[ia])
    print("arm %s inside arm %s: %d verts, max depth %.2f mm" % (a_, b_, int((sd_ < 0).sum()), 1000 * max(0.0, -sd_.min())))
def skin(P): return skin_with(P, TR) + DISP
if me.shape_keys:
    for kb in me.shape_keys.key_blocks:
        P = np.array([d.co[:] for d in kb.data]); Q = skin(P)
        for d, q in zip(kb.data, Q): d.co = q
else:
    P = np.array([v.co[:] for v in me.vertices]); Q = skin(P)
    for v, q in zip(me.vertices, Q): v.co = q
me.update()
# ---------------- обувь и ногти
sh = bpy.data.objects["shoes"]; P = np.array([v.co[:] for v in sh.data.vertices]); Q = P.copy()
for sd, T2, T3 in ((1, T2L, T3L), (-1, T2R, T3R)):
    m = P[:, 0] * sd > 0; wf = (1 - sm((P[m, 2] - (ankL[2] + 0.015)) / 0.06))[:, None]; Q[m] = wf * T3(P[m]) + (1 - wf) * T2(P[m])
for v, q in zip(sh.data.vertices, Q): v.co = q
for sd, nm_ in ((1, "left"), (-1, "right")):
    m = P[:, 0] * sd > 0; wo = wR if sd == 1 else wL; bv = bvh_of(OBP, wo > 0.5); s2, _ = sdist(bv, Q[m][::3]); print("boot %s inside other leg: max depth %.1f mm" % (nm_, 1000 * max(0.0, -s2.min())))
nl = bpy.data.objects["nails"]; P = np.array([v.co[:] for v in nl.data.vertices]); Q = P.copy()
for sd, SD_ in ((1, "L"), (-1, "R")):
    m = np.where(P[:, 0] * sd > 0)[0]; Os = np.array([NI[SD_][f_]["O"] for f_ in FING]); near = np.argmin(np.linalg.norm(P[m][:, None, :] - Os[None], axis=2), axis=1)
    for fi, f_ in enumerate(FING):
        mm = m[near == fi]; Q[mm] = TR["%s3.%s" % (f_, SD_)](P[mm])
    sdn, nnn = sdist(OBS, Q[m]); insn = sdn < 0.0003; Q[m[insn]] += nnn[insn] * (0.0006 - sdn[insn])[:, None]
for v, q in zip(nl.data.vertices, Q): v.co = q
# ---------------- посадка на пол: подошва левого ботинка на z=0
lz = float(Q.min()); SQ = np.array([v.co[:] for v in sh.data.vertices]); zmin = float(SQ[SQ[:, 0] > 0][:, 2].min())
root.location.z = -zmin * k; bpy.context.view_layer.update()
import cv2
dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); em_ = ev.to_mesh()
BW = np.array([v.co[:] for v in em_.vertices]) * k + np.array(root.location); ev.to_mesh_clear()      # мир, после посадки (сглаженная сетка)
hairo = bpy.data.objects.get("hair"); HW = np.zeros((0, 3))
if hairo is not None and hairo.type == 'CURVES':
    pa_ = hairo.data.attributes["position"]; hb = np.zeros(len(pa_.data) * 3, np.float32); pa_.data.foreach_get("vector", hb); HW = hb.reshape(-1, 3) * k + np.array(root.location)
CELL = 0.01; gx0, gy0 = -0.40, float(BW[:, 1].min()) - 0.05; GNX = 81; GNY = int((float(BW[:, 1].max()) + 0.10 - gy0) / CELL) + 1
Hm = np.full((GNY, GNX), 9.0, np.float32); low = BW[BW[:, 2] < 0.95]
ix = np.clip(((low[:, 0] - gx0) / CELL).round().astype(int), 0, GNX - 1); iy = np.clip(((low[:, 1] - gy0) / CELL).round().astype(int), 0, GNY - 1)
np.minimum.at(Hm, (iy, ix), low[:, 2].astype(np.float32)); Hm = cv2.erode(Hm, np.ones((3, 3), np.uint8))
def Hat(x_, y_): return float(Hm[int(np.clip(round((y_ - gy0) / CELL), 0, GNY - 1)), int(np.clip(round((x_ - gx0) / CELL), 0, GNX - 1))])
gxs = gx0 + CELL * np.arange(GNX); gys = gy0 + CELL * np.arange(GNY); GX, GY = np.meshgrid(gxs, gys)
kneeY = float(KL[1] * k); hipY = float(hipL[1] * k)
regL = (GX > 0.02) & (GY > kneeY + 0.17); regR = (GX < -0.02) & (GY > hipY - 0.06)
zL = float(Hm[regL].min()); zR = float(Hm[regR].min())
Hm = np.full((GNY, GNX), 9.0, np.float32); low = low[low[:, 2] > zL - 0.004]                 # голень перед сиденьем подушку не продавливает
ix = np.clip(((low[:, 0] - gx0) / CELL).round().astype(int), 0, GNX - 1); iy = np.clip(((low[:, 1] - gy0) / CELL).round().astype(int), 0, GNY - 1)
np.minimum.at(Hm, (iy, ix), low[:, 2].astype(np.float32)); Hm = cv2.erode(Hm, np.ones((3, 3), np.uint8))
seat_z = max(zL + 0.015, min(zR + 0.004, zL + 0.040))
y_butt = float(BW[(BW[:, 2] > seat_z - 0.03) & (BW[:, 2] < seat_z + 0.12)][:, 1].max())
print("lowest: left side %.3f, right buttock %.3f -> seat z %.3f (left sinks %.0f mm, right %.0f mm), butt y %.3f, knee y %.3f, eye level %.3f" % (zL, zR, seat_z, 1000 * (seat_z - zL), 1000 * (seat_z - zR), y_butt, kneeY, 1.74 * k + root.location.z))
# ---------------- офисное кресло
def mat(name, rgb, rough, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; return m
M_FAB = mat("chair_fabric", (0.035, 0.04, 0.05), 0.92); M_PL = mat("chair_plastic", (0.012, 0.012, 0.014), 0.45); M_CR = mat("chair_chrome", (0.75, 0.76, 0.78), 0.18, 1.0)
parts = []
def box(name, c, size, m, bev=0.02, rx=0.0, rz=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=c); o = bpy.context.active_object; o.name = name; o.scale = size; o.rotation_euler = (rx, 0, rz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bev > 0:
        bv = o.modifiers.new("bev", "BEVEL"); bv.width = bev; bv.segments = 4; bpy.ops.object.modifier_apply(modifier="bev")
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    parts.append(o); return o
def cyl(name, c, r, h, m, rx=0.0, ry=0.0, rz=0.0, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=c, rotation=(rx, ry, rz)); o = bpy.context.active_object; o.name = name
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = len(p.vertices) == 4
    parts.append(o); return o
y_f = kneeY + 0.105; y_b = y_butt + 0.035; cy = (y_f + y_b) / 2; SD = y_b - y_f; SW = 0.46; ST = 0.085
nxs = int(round(SW / CELL)) + 1; nys = int(round(SD / CELL)) + 1; sxs = np.linspace(-SW / 2, SW / 2, nxs); sys_ = np.linspace(y_f, y_b, nys); RR = 0.035
ZT = np.zeros((nys, nxs), np.float32); DP = np.zeros((nys, nxs), np.float32)
for j, yy_ in enumerate(sys_):
    for i, xx_ in enumerate(sxs):
        de = min(xx_ + SW / 2, SW / 2 - xx_, yy_ - y_f, y_b - yy_); zt = seat_z - (RR - math.sqrt(max(RR * RR - (RR - de) ** 2, 0.0)) if de < RR else 0.0)
        ZT[j, i] = zt; DP[j, i] = max(0.0, zt - (Hat(xx_, yy_) - 0.0025))
DPs = cv2.GaussianBlur(DP, (0, 0), 2.2) * 0.9; DP = np.minimum(np.maximum(DP, DPs), ST - 0.02); ZS = ZT - DP
sv = [(float(sxs[i]), float(sys_[j]), float(ZS[j, i])) for j in range(nys) for i in range(nxs)]; sf = [[j * nxs + i, j * nxs + i + 1, (j + 1) * nxs + i + 1, (j + 1) * nxs + i] for j in range(nys - 1) for i in range(nxs - 1)]
ring = [i for i in range(nxs)] + [j * nxs + nxs - 1 for j in range(1, nys)] + [(nys - 1) * nxs + i for i in range(nxs - 2, -1, -1)] + [j * nxs for j in range(nys - 2, 0, -1)]
nb = len(sv); sv += [(sv[r_][0], sv[r_][1], seat_z - ST) for r_ in ring]
for q in range(len(ring)): sf.append([ring[q], nb + q, nb + (q + 1) % len(ring), ring[(q + 1) % len(ring)]])
sf.append([nb + q for q in range(len(ring))])
sme_ = bpy.data.meshes.new("chair_seat"); sme_.from_pydata(sv, [], sf); sme_.update(); sme_.materials.append(M_FAB)
for p_ in sme_.polygons: p_.use_smooth = True
bm_ = bmesh.new(); bm_.from_mesh(sme_); bmesh.ops.recalc_face_normals(bm_, faces=bm_.faces[:]); bm_.to_mesh(sme_); bm_.free()
seat_o = bpy.data.objects.new("chair_seat", sme_); bpy.context.scene.collection.objects.link(seat_o); parts.append(seat_o)
print("seat cushion: max dent %.0f mm" % (1000 * float(DP.max())))
box("chair_seat_shell", (0, cy, seat_z - ST - 0.012), (SW - 0.05, SD - 0.05, 0.03), M_PL, 0.012)
BT = math.radians(9); BH = 0.56; bz = seat_z + 0.13 + BH / 2
def need(Pw, tol):
    m_ = (np.abs(Pw[:, 0]) < 0.21) & (Pw[:, 2] > bz - BH / 2 + 0.02) & (Pw[:, 2] < bz + BH / 2 - 0.01)
    return float((Pw[m_, 1] - tol - (math.sin(BT) * 0.10 - 0.0375 + (Pw[m_, 2] - bz) * math.tan(BT))).max()) if m_.any() else -9.0
by_body = need(BW, 0.006); by_hair = need(HW, 0.014) if len(HW) else -9.0; by = max(by_body, by_hair)
print("backrest y: by body %.3f, by hair %.3f" % (by_body, by_hair))
PZ = PAD[3] * k + root.location.z; PXW = abs(PAD[0]) * k; PYF = PAD[1] * k; PYB = PAD[2] * k; print('armrest: x %.3f, top z %.3f (seat +%.3f), y %.3f..%.3f' % (PXW, PZ, PZ - seat_z, PYF, PYB))
box("chair_back", (0, by + math.sin(BT) * 0.10, bz), (0.46, 0.075, BH), M_FAB, 0.03, rx=-BT)
box("chair_back_shell", (0, by + math.sin(BT) * 0.10 + 0.042, bz), (0.42, 0.02, BH - 0.06), M_PL, 0.008, rx=-BT)
box("chair_spine", (0, by + 0.065, seat_z + 0.07), (0.07, 0.03, 0.34), M_PL, 0.01, rx=-BT * 0.6)
box("chair_spine2", (0, (cy + by + 0.065) / 2 + 0.03, seat_z - ST - 0.03), (0.07, abs(by + 0.065 - cy) + 0.08, 0.028), M_PL, 0.01)
for sg in (1, -1):
    pxo = max(PXW, SW / 2 + 0.032); ax_ = sg * pxo; pyc = (PYF + PYB) / 2; pz0 = seat_z - ST - 0.02; pzb = PZ - PADT * k
    box("chair_arm_post", (ax_, pyc + 0.03, (pzb + pz0) / 2 - 0.004), (0.030, 0.055, pzb - pz0), M_PL, 0.008)
    box("chair_arm_link", (sg * (pxo + SW / 2 - 0.09) / 2, pyc + 0.03, pz0), (pxo - SW / 2 + 0.105, 0.055, 0.026), M_PL, 0.008)
    box("chair_arm_bracket", (sg * (pxo + PXW) / 2, pyc + 0.03, pzb - 0.008), (pxo - PXW + 0.06, 0.07, 0.016), M_PL, 0.006)
    box("chair_arm_pad", (sg * PXW, pyc, PZ - PADT * k / 2), (PADW * k, PYB - PYF, PADT * k), M_PL, 0.012)
zb0 = seat_z - ST - 0.027
cyl("chair_mech", (0, cy, zb0 - 0.02), 0.07, 0.04, M_PL)
cyl("chair_lift", (0, cy, (zb0 + 0.10) / 2), 0.025, zb0 - 0.10, M_CR)
cyl("chair_lift_cover", (0, cy, 0.10 + 0.11), 0.036, 0.20, M_PL)
cyl("chair_hub", (0, cy, 0.105), 0.05, 0.06, M_PL)
for i in range(5):
    an = math.radians(90 + 72 * i); dx, dy = math.cos(an), math.sin(an); L = 0.30
    box("chair_leg", (dx * L / 2, cy + dy * L / 2, 0.092), (L, 0.05, 0.03), M_PL, 0.011, rz=an)
    cyl("chair_caster_stem", (dx * L, cy + dy * L, 0.070), 0.012, 0.03, M_PL, verts=16)
    cyl("chair_caster", (dx * L, cy + dy * L, 0.030), 0.030, 0.045, M_PL, ry=math.pi / 2, rz=an + math.pi / 2)
bpy.ops.object.select_all(action='DESELECT')
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); ch = bpy.context.active_object; ch.name = "chair"
bpy.ops.wm.save_as_mainfile(filepath=S + dst); print("saved", dst, "chair parts", len(parts))
