import json, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"
Qc = np.load(S + "reom/Qc.npy"); qi = list(np.load(S + "reom/Qidx.npy")); LM = json.load(open(S + "ref/landmarks.json")); G = np.load(S + "nw/views_G.npy"); P478 = np.load(S + "reom/P478.npy")
tb = lambda v: np.array([v[0], -v[2], v[1]]); c0 = Qc.mean(0)
for vi in (0, 1, 2, 3):
    D = LM["face%d.png" % vi]; lm = np.array(D["lm"])[:, :2] * [D["w"], D["h"]]; pp = lm[qi]; Z = tb(G[vi][2]); s = (Qc - c0) @ Z; uc = np.array([D["w"] / 2, D["h"] / 2])
    mm = np.linalg.norm(Qc[qi.index(263)] - Qc[qi.index(33)]) / np.linalg.norm(lm[263] - lm[33]) * 1e3
    left = P478[qi, 0] < P478[1, 0]; res = []
    for d in (1e9, 3.0, 2.0, 1.5, 1.2, 1.0, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3):
        k = 1 - s / d; t = (pp - uc) * k[:, None] + uc; A, *_ = np.linalg.lstsq(np.c_[Qc, np.ones(len(Qc))], t, rcond=None); pr = (np.c_[Qc, np.ones(len(Qc))] @ A - uc) / k[:, None] + uc
        e = np.linalg.norm(pr - pp, axis=1) * mm; res.append((d, e.mean(), e[left].mean(), e[~left].mean()))
    print("кадр %d: " % vi + "; ".join("d=%s: %.2f (л %.2f/п %.2f)" % ("∞" if d > 1e8 else "%.1f" % d, m, l, r) for d, m, l, r in res))
