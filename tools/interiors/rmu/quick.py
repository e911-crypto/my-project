"""Быстрый просмотр геометрии без Cycles (точками с буфером глубины; память до нескольких ГБ — запускать только под heavy.lock при free ≥ 4 ГБ): quick.py <geo.pkl> <signs.png> <папка вывода> <Ш> <В> имя:x,y,z,tx,ty,tz,fov …"""
import sys, pickle, math, numpy as np, cv2, os
import rm_mats, rm_tools
for m in ("rm_shop_parts", "rm_store_parts"):
    try: __import__(m)
    except ImportError: pass
R = pickle.load(open(sys.argv[1], "rb"))["R"]; tex = cv2.imread(sys.argv[2])[..., ::-1]; OUT = sys.argv[3]; W, H = int(sys.argv[4]), int(sys.argv[5]); names = R.mats
T, UVs, C, SG = [], [], [], []
col = np.array([(0.35, 0.33, 0.3) if k.startswith("scan_") else tuple(rm_mats.MATS.get(k, {}).get("c", (0.5, 0.5, 0.5)))[:3] for k in names], "f4"); em = np.array([bool(rm_mats.MATS.get(k, {}).get("e")) for k in names]); gl = np.array([bool(rm_mats.MATS.get(k, {}).get("glass")) for k in names]); sg = np.array([k.startswith(("signa", "signst")) for k in names])
for c in R.items: F = c["F"].astype(int); M = c["M"].astype(int); k = ~gl[M]; T.append(np.asarray(c["P"], "f4")[F[k]]); UVs.append(np.asarray(c["UV"], "f4")[F[k]]); C.append(M[k])
del R; T = np.concatenate(T); U = np.concatenate(UVs); M = np.concatenate(C); del UVs, C
while True:                                                    # длинные грани — пополам
    e = np.stack([np.linalg.norm(T[:, (i + 1) % 3] - T[:, i], axis=1) for i in range(3)], 1); i = e.argmax(1); b = e.max(1) > 0.45
    if not b.any(): break
    j = np.where(b)[0]; i = i[j]; t, u = T[j], U[j]; r = np.arange(len(j)); a, q, o = t[r, i], t[r, (i + 1) % 3], t[r, (i + 2) % 3]; ua, uq, uo = u[r, i], u[r, (i + 1) % 3], u[r, (i + 2) % 3]; m, um = (a + q) / 2, (ua + uq) / 2
    T = np.concatenate([T[~b], np.stack([a, m, o], 1), np.stack([m, q, o], 1)]); U = np.concatenate([U[~b], np.stack([ua, um, uo], 1), np.stack([um, uq, uo], 1)]); M = np.concatenate([M[~b], M[j], M[j]])
N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); print("граней", len(T)); rs = np.random.RandomState(0); SS = 2; w, h = W * SS, H * SS
for a in sys.argv[6:]:
    nm, q = a.split(":"); v = list(map(float, q.split(","))); e, t = np.array(v[:3], "f4"), np.array(v[3:6], "f4"); f = (t - e) / np.linalg.norm(t - e); r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); up = np.cross(r, f); K = np.stack([r, up, f], 1).astype("f4"); s = w / 2 / math.tan(math.radians(v[6] if len(v) > 6 else 75) / 2)
    Q = (T - e) @ K; fr = ((T.mean(1) - e) * N).sum(1) < 0; z = Q[..., 2]; ok = (z.min(1) > 0.05) & fr; x = Q[..., 0] / np.maximum(z, .05) * s + w / 2; y = h / 2 - Q[..., 1] / np.maximum(z, .05) * s; ok &= (x.max(1) > 0) & (x.min(1) < w) & (y.max(1) > 0) & (y.min(1) < h); j = np.where(ok)[0]; ar = np.abs((x[j, 1] - x[j, 0]) * (y[j, 2] - y[j, 0]) - (x[j, 2] - x[j, 0]) * (y[j, 1] - y[j, 0])) / 2; n = np.ceil(ar * 2.2 + 0.6).astype(int)
    Z = np.full(w * h, 1e9, "f4"); I = np.zeros((w * h, 3), "f4"); I[:] = (0.80, 0.88, 0.95); cs = np.cumsum(n); st = 0
    while st < len(j):
        en = max(st + 1, np.searchsorted(cs, (cs[st - 1] if st else 0) + 3000000)); jj = np.repeat(j[st:en], n[st:en]); st = en; a_, b_ = rs.rand(len(jj)).astype("f4"), rs.rand(len(jj)).astype("f4"); k = a_ + b_ > 1; a_[k], b_[k] = 1 - a_[k], 1 - b_[k]; bc = np.stack([1 - a_ - b_, a_, b_], 1); p = np.einsum("nk,nkc->nc", bc, Q[jj]); X = (p[:, 0] / p[:, 2] * s + w / 2).astype(int); Y = (h / 2 - p[:, 1] / p[:, 2] * s).astype(int); g = (X >= 0) & (X < w) & (Y >= 0) & (Y < h); jj, p, X, Y, bc = jj[g], p[g], X[g], Y[g], bc[g]; ix = Y * w + X; o = np.argsort(-p[:, 2], kind="stable"); ix, jj, zz, bc = ix[o], jj[o], p[o, 2], bc[o]; _, la = np.unique(ix[::-1], return_index=True); la = len(ix) - 1 - la; ix, jj, zz, bc = ix[la], jj[la], zz[la], bc[la]; g = zz < Z[ix]; ix, jj, zz, bc = ix[g], jj[g], zz[g], bc[g]; Z[ix] = zz
        c = col[M[jj]].copy(); sq = sg[M[jj]]
        if sq.any(): uv = np.einsum("nk,nkc->nc", bc[sq], U[jj[sq]]); c[sq] = tex[np.clip((uv[:, 1] * tex.shape[0]).astype(int), 0, tex.shape[0] - 1), np.clip((uv[:, 0] * tex.shape[1]).astype(int), 0, tex.shape[1] - 1)] / 255.0
        nn = N[jj]; d = -(nn @ f); sh = 0.42 + 0.30 * np.clip(nn[:, 1], 0, 1) + 0.12 * np.abs(nn[:, 0]) + 0.28 * np.clip(d, 0, 1); I[ix] = np.where(em[M[jj]][:, None], 1.0, c * np.minimum(sh, 1.0)[:, None])
    d = Z.reshape(h, w); lz = np.log(np.minimum(d, 60.0)); ao = np.clip(1 - 2.2 * np.clip(lz - cv2.GaussianBlur(lz, (0, 0), 9), 0, 0.25), 0.4, 1); im = I.reshape(h, w, 3) * ao[..., None]; im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA); cv2.imwrite(OUT + "/q_%s.png" % nm, (np.clip(im, 0, 1) * 255).astype("u1")[..., ::-1]); print(nm, "точек", int(n.sum()))
