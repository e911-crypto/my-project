"""Сечение модели плоскостью w = 0 поверх разреза 9JB04221: over.png и отклонения (нижняя половина — муфты отпущены)."""
import bpy, os, sys, numpy as np, re, collections
from PIL import Image, ImageDraw
from scipy import ndimage as ND
sys.argv = ["uv.py", "0", "1", "0", "1"]; R = os.environ["R"] + "/tx/"; ns = {"__name__": "x"}; exec(open(R + "uv.py").read(), ns); im, K, X0, YA = ns["im"], ns["K"], ns["X0"], ns["axis"]()
bpy.ops.wm.open_mainfile(filepath=R + "inner/inner.blend"); s = 3.0; u0, u1, v0, v1 = 0, 950, -350, 350
b = (X0 + u0 * K, YA - v1 * K, X0 + u1 * K, YA - v0 * K); W = int((u1 - u0) * s), int((v1 - v0) * s); g = im.transform(W, Image.EXTENT, b, Image.BICUBIC).convert("L"); bk = np.array(g) < 128
dt = ND.distance_transform_edt(~bk) / s; c = Image.fromarray(np.where(bk, 150, 255).astype(np.uint8)).convert("RGB"); d = ImageDraw.Draw(c); res = []
for o in bpy.data.collections["tx_inner"].objects:
    me = o.data; me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); t = t.reshape(-1, 3); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); m = np.array(o.matrix_world); V = (V.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]) * 1e3
    y = V[:, 1] + 0.013; q = y[t]; k = (q.min(1) < 0) & (q.max(1) >= 0)
    if not k.any(): continue
    S = []
    for f in t[k]:
        P = [V[f[i]] + (V[f[(i + 1) % 3]] - V[f[i]]) * (y[f[i]] / (y[f[i]] - y[f[(i + 1) % 3]])) for i in range(3) if (y[f[i]] < 0) != (y[f[(i + 1) % 3]] < 0)]
        if len(P) == 2: S.append((P[0][0], P[0][2], P[1][0], P[1][2]))
    S = np.array(S); h = abs(hash(o.name.split("@")[1])); col = [(200, 0, 0), (0, 90, 220), (0, 140, 60), (190, 90, 0), (130, 0, 170), (0, 140, 150)][h % 6]; pts = []
    for a, e, p, r in S:
        d.line([((a - u0) * s, (v1 - e) * s), ((p - u0) * s, (v1 - r) * s)], fill=col, width=1); L = np.hypot(p - a, r - e); n = max(2, int(L / 0.5)); f = np.linspace(0, 1, n); pts.append(np.stack([a + (p - a) * f, e + (r - e) * f], 1))
    PA = np.concatenate(pts); best = None
    for sg in (1, -1):                                          # половина разреза, где деталь показана в своём сечении
        P = PA[(PA[:, 1] * sg > 5) & (abs(PA[:, 1]) < v1) & (PA[:, 0] > 0) & (PA[:, 0] < u1)]
        if len(P) <= 20: continue
        z = dt[((v1 - P[:, 1]) * s).astype(int).clip(0, W[1] - 1), ((P[:, 0] - u0) * s).astype(int).clip(0, W[0] - 1)]; r = (np.percentile(z, 90), np.median(z), z.max(), len(P), o.name, P[z.argmax()], (z < 1.0).mean()); best = r if best is None or r[:1] < best[:1] else best
    if best: res.append(best)
c.save(R + "inner/over.png"); al = sum(r[3] for r in res); print("точек сечения", al, "среднее по медианам %.2f мм; доля ≤ 1 мм %.0f %%" % (np.average([r[1] for r in res], weights=[r[3] for r in res]), 100 * sum(r[6] * r[3] for r in res) / al))
bst = {}
for r in res:
    k = r[4].split(".")[0]
    if k not in bst or r[0] < bst[k][0]: bst[k] = r
w = sum(r[3] for r in bst.values()); print("по номерам деталей (%d): медиана %.2f мм; доля точек ≤ 1 мм %.0f %%, ≤ 2 мм по p90: %d деталей" % (len(bst), np.average([r[1] for r in bst.values()], weights=[r[3] for r in bst.values()]), 100 * sum(r[6] * r[3] for r in bst.values()) / w, sum(r[0] <= 2 for r in bst.values())))
for k, (p9, md, mx, n, nm, w, fr) in sorted(bst.items(), key=lambda x: -x[1][0]):
    print("%5.1f p90  %4.1f мед  %5.1f макс (u %.0f, v %.0f)  %3.0f %%  %s" % (p9, md, mx, w[0], w[1], 100 * fr, k))
