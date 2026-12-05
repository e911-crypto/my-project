"""Оценка суставов присланной модели тела по геометрии → reom/src_cgc.npz (P, F, имена и координаты суставов)."""
import numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"
z = np.load(S + "reom/src_cgc_raw.npz", allow_pickle=True); P = z["P"]; F = z["F"]; H = float(z["H"])
sl = lambda zz, d=0.006: P[np.abs(P[:, 2] - zz) < d * H]
mid = P[(np.abs(P[:, 0]) < 0.004 * H) & (P[:, 2] > 0.3 * H) & (P[:, 2] < 0.6 * H)]; z_cr = mid[:, 2].min()
z_hip = z_cr + 0.05 * H; t = sl(z_hip); t = t[np.abs(t[:, 0]) < 0.13 * H]; J = {}
for sd, sx in ((".L", 1.0), (".R", -1.0)):
    J["thigh" + sd + "_head"] = np.array([sx * 0.055 * H, t[:, 1].mean(), z_hip])
    leg = lambda zz: (lambda q: q[(q[:, 0] * sx > 0) & (np.abs(q[:, 0]) < 0.13 * H)])(sl(zz))
    zk = 0.285 * H; q = leg(zk); J["thigh" + sd + "_tail"] = np.array([0.5 * (q[:, 0].min() + q[:, 0].max()), 0.5 * (q[:, 1].min() + q[:, 1].max()), zk])
    zs = np.arange(0.04, 0.085, 0.004) * H; wd = [np.ptp(leg(zz)[:, 0]) + np.ptp(leg(zz)[:, 1]) for zz in zs]; za = zs[int(np.argmin(wd))]; q = leg(za)
    J["shin" + sd + "_tail"] = np.array([0.5 * (q[:, 0].min() + q[:, 0].max()), 0.5 * (q[:, 1].min() + q[:, 1].max()), za])
    arm = P[(P[:, 0] * sx > 0.14 * H) & (P[:, 2] > 0.45 * H)]; xs = np.linspace(0.145 * H, np.abs(arm[:, 0]).max(), 40); cen = []
    for a_, b_ in zip(xs[:-1], xs[1:]):
        q = arm[(np.abs(arm[:, 0]) >= a_) & (np.abs(arm[:, 0]) < b_)]
        if len(q) > 6: cen.append([sx * 0.5 * (a_ + b_), 0.5 * (q[:, 1].min() + q[:, 1].max()), 0.5 * (q[:, 2].min() + q[:, 2].max())])
    cen = np.array(cen); d0 = cen[4] - cen[0]; d0 /= np.linalg.norm(d0)                         # направление плеча у подмышки
    sh = cen[0] - d0 * ((np.abs(cen[0, 0]) - 0.088 * H) / abs(d0[0])); tip = arm[np.argmax(np.abs(arm[:, 0]))]
    path = np.vstack([sh, cen, tip]); seg = np.linalg.norm(np.diff(path, axis=0), axis=1); cum = np.r_[0, np.cumsum(seg)]; Ltot = cum[-1]
    at = lambda f: np.array([np.interp(f * Ltot, cum, path[:, k]) for k in range(3)])
    J["upper_arm" + sd + "_head"] = sh; J["upper_arm" + sd + "_tail"] = at(0.423); J["forearm" + sd + "_tail"] = at(0.755)
    if sx > 0: print("рука: длина плечо–кончики пальцев %.3f H; угол плеча от вертикали %.0f°" % (Ltot / H, np.degrees(np.arctan2(abs(d0[0]), -d0[2]))))
nk = sl(0.85 * H); nk = nk[np.abs(nk[:, 0]) < 0.06 * H]; J["spine.003_tail"] = np.array([0.0, 0.5 * (nk[:, 1].min() + nk[:, 1].max()), 0.835 * H])
for k, v in J.items(): print("  %-18s %s H" % (k, (v / H).round(3)))
np.savez(S + "reom/src_cgc.npz", P=P, F=F, names=np.array(list(J)), J=np.array([J[k] for k in J]), H=H)
