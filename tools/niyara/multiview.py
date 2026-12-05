"""Целевая 3D-форма лица по четырём ракурсам (три почти анфас + поворот ≈ 40°): для каждой из 478 точек решается задача
наименьших квадратов — координаты в плоскости кадра каждого ракурса надёжны (вес 1), оценка глубины слабая (вес WZ).
Итог — в осях модели лица: X вправо на портрете, −Y к зрителю, Z вверх, середина зрачков в нуле, расстояние между зрачками 61,6 мм."""
import json, math, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"
D = json.load(open(S + "ref/landmarks.json")); WZ = 0.15
def rot(ax, a):
    c, s = math.cos(a), math.sin(a)
    return np.array({"z": [[c, -s, 0], [s, c, 0], [0, 0, 1]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]]}[ax])
pairs = [(33, 263), (133, 362), (61, 291), (234, 454), (132, 361), (58, 288), (93, 323), (127, 356), (50, 280), (205, 425)]
views = []
for k in ("face0.png", "face1.png", "face2.png", "face3.png"):
    r = D[k]; lm = np.array(r["lm"]); w, h = r["w"], r["h"]
    P = np.stack([lm[:, 0] * w, -lm[:, 1] * h, -lm[:, 2] * w], 1)            # кадр: x вправо, y вверх, z к зрителю (пиксели)
    R = np.array(r["M"])[:3, :3]; R = R / np.cbrt(abs(np.linalg.det(R)))
    c0 = P[:468].mean(0); C = (P - c0) @ R; G = R.copy()
    il, ir = C[468], C[473]; roll = math.atan2(ir[1] - il[1], ir[0] - il[0]); C = C @ rot("z", roll); G = G @ rot("z", roll)
    dz = np.mean([C[b][2] - C[a][2] for a, b in pairs]); dx = np.mean([C[b][0] - C[a][0] for a, b in pairs]); yaw = math.atan2(dz, dx)
    if abs(yaw) < 0.3: C = C @ rot("y", -yaw); G = G @ rot("y", -yaw)
    views.append({"name": k, "P": P, "G": G, "F": C, "yaw": r["yaw"]})          # P − c0 = F @ G^T
CORN = [33, 133, 362, 263]
def norm(F, d0=None):
    c = F[CORN].mean(0); s = 1.0 if d0 is None else d0 / np.linalg.norm(F[263] - F[33]); return (F - c) * s
def norm0(F):                                                # один ракурс: масштаб по зрачкам (в анфас они смотрят в камеру)
    s = 0.0616 / np.linalg.norm((F[473] - F[468])[:2]); return (F - F[CORN].mean(0)) * s
Fs = [norm0(v["F"]) for v in views[:3]]
F0 = Fs[0]; F = np.mean(Fs, 0); d0 = np.linalg.norm(F[263] - F[33])
mir = np.array([np.argmin(np.linalg.norm(F[:468] - F[i] * [-1, 1, 1], axis=1)) for i in range(478)])     # зеркальная точка
RIGID = np.arange(478) < 468                                 # радужки не жёсткие (взгляд) — в решении не участвуют
drop = {v["name"]: np.zeros(478, bool) for v in views}
for it in range(8):
    A = np.zeros((478, 3, 3)); B = np.zeros((478, 3))
    for v in views:
        G = v["G"]; cam = F @ G.T; big = abs(v["yaw"]) > 20
        wv = np.where(RIGID, 1.0, 0.0)
        if big:
            wv = wv * np.where(cam[:, 2] < cam[mir, 2] - 0.004, 0.15, 1.0) * 0.7      # дальняя от камеры половина лица — малый вес
            wv[drop[v["name"]]] = 0.0
        X = v["P"][:, :2]; Y = cam[:, :2]
        xm, ym = (X * wv[:, None]).sum(0) / wv.sum(), (Y * wv[:, None]).sum(0) / wv.sum()
        s = ((X - xm) * (Y - ym) * wv[:, None]).sum() / (((X - xm) ** 2) * wv[:, None]).sum()
        obs = np.zeros((478, 3)); obs[:, :2] = (X - xm) * s + ym
        zc = v["P"][:, 2] * s; obs[:, 2] = zc - (zc * wv).sum() / wv.sum() + (cam[:, 2] * wv).sum() / wv.sum()
        v["res"] = np.linalg.norm(obs[:, :2] - Y, axis=1); v["w"] = wv; v["obs"] = obs
        if big and it >= 3: drop[v["name"]] = v["res"] > 0.005                          # грубые расхождения (мимика, перекрытие) отбрасываются
        for kk, wk in ((0, 1.0), (1, 1.0), (2, WZ)):
            g = G[kk]; A += (wv * wk)[:, None, None] * np.outer(g, g)[None]; B += (wv * wk)[:, None] * obs[:, kk][:, None] * g[None]
    Fn = F.copy(); Fn[:468] = np.linalg.solve(A[:468], B[:468, :, None])[..., 0]; F = norm(Fn, d0)
# радужки: в плоскости лица — по анфасам, глубина — вместе с углами своего глаза
for ids, cr in ((range(468, 473), (33, 133)), (range(473, 478), (362, 263))):
    for i in ids:
        F[i, :2] = np.mean([f[i, :2] - f[list(cr), :2].mean(0) for f in Fs], 0) + F[list(cr), :2].mean(0); F[i, 2] = F[list(cr), 2].mean()
mid = (F[468] + F[473]) / 2; F = F - mid; F0 = F0 - (F0[468] + F0[473]) / 2
print("расстояние между зрачками в итоговой форме: %.2f мм; отброшено точек ракурса 3/4: %d" % (np.linalg.norm(F[473] - F[468]) * 1e3, drop["face3.png"].sum()))
for v in views: print("%s (поворот %.0f°): остаток в плоскости кадра — средний %.2f мм, p90 %.2f мм" % (v["name"], v["yaw"], v["res"][:468][v["w"][:468] > 0.5].mean() * 1e3, np.percentile(v["res"][:468][v["w"][:468] > 0.5], 90) * 1e3))
d = F - F0
print("поправка к оценке по одному анфасу, мм: по глубине средняя %.2f, p90 %.2f, макс %.2f; в плоскости лица средняя %.2f" % (np.abs(d[:468, 2]).mean() * 1e3, np.percentile(np.abs(d[:468, 2]), 90) * 1e3, np.abs(d[:468, 2]).max() * 1e3, np.linalg.norm(d[:468, :2], axis=1).mean() * 1e3))
for nm, i in (("кончик носа", 1), ("переносица", 168), ("подбородок", 152), ("верхняя губа", 0), ("нижняя губа", 17), ("скула Л", 234), ("скула П", 454), ("лоб", 10)):
    print("  %-13s глубина относительно зрачков: один анфас %+.1f мм → четыре ракурса %+.1f мм" % (nm, F0[i, 2] * 1e3, F[i, 2] * 1e3))
V = np.stack([F[:, 0], -F[:, 2], F[:, 1]], 1)
np.save(S + "nw/face_V478_mv.npy", V); np.save(S + "nw/face_V478_single.npy", np.stack([F0[:, 0], -F0[:, 2], F0[:, 1]], 1))

np.save(S + "nw/views_G.npy", np.array([v["G"] for v in views]))
