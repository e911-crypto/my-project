"""Формы колебаний гибкой мачты: конусный стеклопластиковый прут на пружинном основании, флажок и огонёк на конце, вес учтён (прижимает прут вниз).
python3 whip_modes.py → таблицы для scripts/world/whip_flag.gd"""
import numpy as np
from scipy.linalg import eigh
L, N = 2.3, 16; E, RHO = 40e9, 1900.; R0, R1 = .0056, .0036; KB = 110.      # KB — жёсткость пружины основания, Н·м/рад (ОЦЕНКА: заводская пружина держит прут прямо, при ударе клонится)
FLAG, LAMP, YF = .045, .022, (2.0, 2.3)      # флажок 0,40×0,30 м из ПВХ-ткани 0,3 кг/м² с карманом; огонёк
le = L / N; r = lambda s: R0 + (R1 - R0) * s / L; n = 2 * (N + 1); K = np.zeros((n, n)); M = np.zeros((n, n)); G = np.zeros((n, n))
ml = lambda s: RHO * np.pi * r(s) ** 2
sm = (np.arange(N) + .5) * le
above = lambda s: LAMP + sum(ml(q) * le for q in sm if q > s) + FLAG * np.clip((YF[1] - s) / (YF[1] - YF[0]), 0, 1)
for i, s in enumerate(sm):
    EI = E * np.pi * r(s) ** 4 / 4; m = ml(s) + (FLAG / .3 if s > YF[0] else 0); d = slice(2 * i, 2 * i + 4); P = above(s) * 9.81
    K[d, d] += EI / le ** 3 * np.array([[12, 6 * le, -12, 6 * le], [6 * le, 4 * le ** 2, -6 * le, 2 * le ** 2], [-12, -6 * le, 12, -6 * le], [6 * le, 2 * le ** 2, -6 * le, 4 * le ** 2]])
    M[d, d] += m * le / 420 * np.array([[156, 22 * le, 54, -13 * le], [22 * le, 4 * le ** 2, 13 * le, -3 * le ** 2], [54, 13 * le, 156, -22 * le], [-13 * le, -3 * le ** 2, -22 * le, 4 * le ** 2]])
    G[d, d] += P / (30 * le) * np.array([[36, 3 * le, -36, 3 * le], [3 * le, 4 * le ** 2, -3 * le, -le ** 2], [-36, -3 * le, 36, -3 * le], [3 * le, -le ** 2, -3 * le, 4 * le ** 2]])
M[-2, -2] += LAMP; K[1, 1] += KB; K = K - G; f = np.arange(1, n); w2, V = eigh(K[np.ix_(f, f)], M[np.ix_(f, f)]); w = np.sqrt(w2[:3])
print("частоты, Гц", np.round(w / 2 / np.pi, 2), " масса прута", round(sum(ml(q) * le for q in sm), 3), "кг")
Ph = np.zeros((3, N + 1)); Sl = np.zeros((3, N + 1))
for k in range(3):
    v = np.r_[0, V[:, k]]; v = v * np.sign(v[-2]) / abs(v[-2]); Ph[k], Sl[k] = v[0::2], v[1::2]; mk = v @ M @ v; ma = np.zeros(n); ma[0::2] = 1; print(f"форма {k}: модальная масса {mk:.4f} кг, доля от ускорения основания {(v @ M @ ma) / mk:.3f}")
    print("  OM", round(w[k], 3), "MM", round(mk, 5), "PA", round((v @ M @ ma) / mk, 4)); print("  SL", np.round(Sl[k], 4).tolist()); print("  PH", np.round(Ph[k], 4).tolist())
# прогиб конца под потоком: сопротивление прута и флажка
for V_ in (5, 10, 16.7):
    q = .5 * 1.2 * V_ ** 2; F = np.zeros(n)
    for i, s in enumerate(sm): F[[2 * i, 2 * i + 2]] += q * 1.1 * 2 * r(s) * le / 2 + (q * .12 * .13 / 2 / 2 if s > YF[0] else 0)
    u = np.linalg.solve(K[np.ix_(f, f)], F[f]); md = [(Ph[k] @ F[0::2]) / ((np.r_[0, V[:, k]] / V[-2, k]) @ M @ (np.r_[0, V[:, k]] / V[-2, k])) / w2[k] for k in range(3)]; print(V_, "м/с: конец", round(u[-2], 3), "м; тремя формами", round(sum(md), 3), "; наклон у основания", round(np.degrees(u[0]), 1), "°")
