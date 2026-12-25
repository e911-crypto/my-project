"""Сглаживание запечённого света по физике: чем дальше от точки окружающие поверхности, тем плавнее на ней меняется рассеянный свет (Ward, кэш освещённости).
Радиус = доля среднегармонического расстояния до окружения; у стыков, ножек и коробок он мал — контактные тени остаются резкими."""
import numpy as np, cv2
LV = [0.0, 0.03, 0.06, 0.12, 0.24]                    # ступени сглаживания, м
def tree(Pm, Fm):
    import bpy; from mathutils.bvhtree import BVHTree; return BVHTree.FromPolygons([tuple(p) for p in Pm.tolist()], [tuple(f) for f in Fm.tolist()])
def covered(TP, TN, ok, bv, d=0.02):
    """Точки, прижатые другим предметом (за лампой, под ножкой): их свет наружу не виден и соседям мешать не должен."""
    from mathutils import Vector; P = TP[ok].astype(float); N = TN[ok].astype(float); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); O = (P + N * 0.0006).tolist(); N = N.tolist(); c = np.zeros(ok.shape, bool); c[ok] = [bv.ray_cast(Vector(o), Vector(n), d)[0] is not None for o, n in zip(O, N)]; return c
def radius(TP, TN, ok, nray=32, step=4, bv=None):
    from mathutils import Vector; from scipy.spatial import cKDTree
    yy, xx = np.nonzero(ok); k = ((yy % step) == 0) & ((xx % step) == 0); lab = np.zeros(ok.shape, 'i4')
    S = np.stack([yy[k], xx[k]], 1); rs = np.random.RandomState(7); u = (np.arange(nray) + 0.5) / nray; phi = np.arange(nray) * 2.399963; r = np.sqrt(u); D = np.stack([r * np.cos(phi), r * np.sin(phi), np.sqrt(1 - u)], 1); H = np.empty(len(S), 'f4')
    for i, (y, x) in enumerate(S):
        n = TN[y, x] / max(np.linalg.norm(TN[y, x]), 1e-9); a = np.cross(n, (0, 1, 0) if abs(n[1]) < 0.9 else (1, 0, 0)); a /= np.linalg.norm(a); b = np.cross(n, a); o = Vector((TP[y, x] + n * 0.002).tolist()); d = D @ np.stack([a, b, n]); s = 0.0
        for q in d.tolist():
            h = bv.ray_cast(o, Vector(q), 8.0)[3]; s += 1.0 / max(h if h is not None else 8.0, 0.005)
        H[i] = nray / s
    t = cKDTree(TP[S[:, 0], S[:, 1]]); P = TP[ok]; dd, ii = t.query(P, 4, workers=2); w = 1 / (dd + 0.01); g = np.exp((np.log(H[ii]) * w).sum(1) / w.sum(1)); R = np.zeros(ok.shape, 'f4'); R[ok] = g; return R
def smooth(raw, dn, U2F, RES, dens, R, ok, frac=0.16, isl=None):
    """raw — расчёт, dn — после подавления шума (для мелких мест), isl — номер островка у треугольника."""
    out = dn.copy().astype('f4'); sg = np.clip(R * frac, 0, LV[-1]); od = np.argsort(isl, kind='stable'); cut = np.where(np.diff(isl[od]))[0] + 1
    for g in np.split(od, cut):
        q = U2F[g] * RES - 0.5; x0, y0 = np.maximum(np.floor(q.reshape(-1, 2).min(0)).astype(int) - 1, 0); x1, y1 = np.minimum(np.ceil(q.reshape(-1, 2).max(0)).astype(int) + 2, RES); m = np.zeros((y1 - y0, x1 - x0), 'u1')
        for t in q: cv2.fillConvexPoly(m, np.round((t - (x0, y0)) * 16).astype('i4'), 1, shift=4)
        m &= ok[y0:y1, x0:x1].astype('u1'); s = sg[y0:y1, x0:x1]
        if m.sum() < 4: continue
        M = m.astype('f4'); lv = [dn[y0:y1, x0:x1].astype('f4')]; X = raw[y0:y1, x0:x1].astype('f4')
        # выбросы расчёта (светлячки): не выше 4-кратной местной средней — убранная энергия возвращается сглаживанием соседей
        for a in LV[1:]:
            p = max(a * dens, 0.6); W = cv2.GaussianBlur(M, (0, 0), p); B = cv2.GaussianBlur(X * M[..., None], (0, 0), p) / np.maximum(W, 1e-6)[..., None]; lv.append(B if B.ndim == 3 else B[..., None])
        f = np.interp(s, LV, range(len(LV))); i = np.clip(f.astype(int), 0, len(LV) - 2); w = (f - i)[..., None]; L = np.stack(lv); yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]; v = L[i, yy, xx] * (1 - w) + L[i + 1, yy, xx] * w; k = m > 0; out[y0:y1, x0:x1][k] = v[k]
    return out
def islands(F, U2):
    """Островки = связные по вершинам карты треугольники."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    _, inv = np.unique(np.round(U2[F.ravel()] * 1e5).astype('i8'), axis=0, return_inverse=True); f = inv.reshape(-1, 3); n = f.max() + 1; i = np.r_[f[:, 0], f[:, 1]]; j = np.r_[f[:, 1], f[:, 2]]; return connected_components(coo_matrix((np.ones(len(i)), (i, j)), (n, n)), False)[1][f[:, 0]]
