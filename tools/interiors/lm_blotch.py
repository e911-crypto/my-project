"""Пятнистость запечённого света на стенах: python3 lm_blotch.py <имя> <папка расчёта>. Полоса масштабов 6 см … 40 см, в % от местной яркости (медиана по точкам стен)."""
import sys, os, pickle, numpy as np, cv2; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); B = sys.argv[2]
G = pickle.load(open(B + "/geo.pkl", "rb")); g = G["G"]; lm = g["lm"]; dens = G["dens"]; F, M, U, N = lm["F"], lm["M"], lm["U2"], lm["N"]; names = g["names"]; wall = [i for i, k in enumerate(names) if k.startswith("paint_") and k != "paint_red"]; print("материалы стен:", [names[i] for i in wall], "плотность %.1f т/м" % dens)
def bp(x, m, a, b):
    m = m.astype('f4'); f = lambda s: cv2.GaussianBlur(x * m, (0, 0), s) / np.maximum(cv2.GaussianBlur(m, (0, 0), s), 1e-6); return (f(a) - f(b)) / np.maximum(f(b), 1e-6)
for nm in ("el_t", "sky_t"):
    raw = np.load(B + "/%s.npy" % nm).mean(-1).astype('f4'); src = {"расчёт": raw}
    f = B + ("/lm_e.npy" if nm == "el_t" else "/lm_s.npy")
    if os.path.exists(f): src["в игре"] = np.load(f).astype('f4').mean(-1)
    RES = raw.shape[0]; m = np.zeros((RES, RES), 'u1'); k = np.isin(M, wall) & (np.abs(N[F[:, 0]][:, 1]) < 0.1)
    for t in U[F[k]]: cv2.fillConvexPoly(m, np.round((t * RES - 0.5) * 16).astype('i4'), 1, shift=4)
    m = cv2.erode(m, np.ones((3, 3), 'u1')); inn = cv2.erode(m, np.ones((9, 9), 'u1')) > 0
    for s, x in src.items(): q = bp(x, m, 0.06 * dens / 2, 0.4 * dens / 2)[inn]; print(nm, s, "точек", len(q), "медиана |отклонения| %.2f%%, 90-й процентиль %.2f%%" % (100 * np.median(np.abs(q)), 100 * np.percentile(np.abs(q), 90)))
