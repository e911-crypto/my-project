"""Диагностика вида сбоку: для пикселей расхождения масок (кадр 3) — что на луче камеры: есть ли оболочка волос, какая у неё прозрачность,
что на изображении в этой точке. python v3_diag.py -- model.blend masks.npy"""
import bpy, sys, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); ph, mh, ps, ms, roi = np.load(a[1]); RES = 1024; OS = 0.40
G = np.load(S + "nw/views_G.npy")[3]; tb = lambda v: np.array([v[0], -v[2], v[1]]); X, Y, Z = tb(G[0]), tb(G[1]), tb(G[2]); ctr = np.array([0.0, 0.05, 1.70])
h = bpy.data.objects["hair"]; hm_ = h.data; hm_.calc_loop_triangles(); HV = np.array([v.co[:] for v in hm_.vertices]); tris = [t.vertices[:] for t in hm_.loop_triangles]; bvh = BVHTree.FromPolygons(HV.tolist(), tris)
uvl = hm_.uv_layers[0].data; tri_uv = [[tuple(uvl[l].uv) for l in t.loops] for t in hm_.loop_triangles]
img = [n.image for n in hm_.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE' and "in" not in n.image.name][0]; w_, h_ = img.size; A = np.array(img.pixels[:], np.float32).reshape(h_, w_, 4)[..., 3]
o = bpy.data.objects["cm_reom"]; dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).to_mesh(); ev.calc_loop_triangles(); sk = BVHTree.FromPolygons([v.co[:] for v in ev.vertices], [t.vertices[:] for t in ev.loop_triangles if t.material_index >= 3])
def ray(px, py):
    p = ctr + X * ((px - RES / 2) / RES * OS) + Y * ((RES / 2 - py) / RES * OS) + Z * 1.0; return Vector(p), Vector(-Z)
def analyse(mask, name):
    ys, xs = np.nonzero(mask & roi); n = len(ys)
    if n == 0: print(name, "— нет"); return
    idx = np.random.default_rng(0).choice(n, min(n, 1500), replace=False); nohit = 0; alow = 0; behind = 0; alphas = []; hits = []
    for k in idx:
        o_, d_ = ray(xs[k], ys[k]); hs = sk.ray_cast(o_, d_, 3.0); ds = hs[3] if hs[0] is not None else 9.0; best = None; t0 = 0.0; org = o_.copy()
        for _ in range(8):                                   # все пересечения оболочки до кожи
            r = bvh.ray_cast(org, d_, 3.0)
            if r[0] is None: break
            t0 += r[3]
            if t0 > ds + 1e-4: break
            b = np.array(mathutils_bary(r[0], r[2])); uv = sum(np.array(tri_uv[r[2]][i]) * b[i] for i in range(3)); al = A[int(uv[1] * h_) % h_, int(uv[0] * w_) % w_]; best = al if best is None else max(best, al); hits.append((round((uv[0] * 360 - 180) / 15) * 15, round((1 - uv[1]) * 10) / 10, "изн" if r[1].dot(d_) > 0 else "лиц", al >= 0.5)); org = r[0] + d_ * 1e-4; t0 += 1e-4
        if best is None: nohit += 1
        else: alphas.append(best); alow += best < 0.5
    print("%s: площадь %.1f см²; на луче до кожи НЕТ оболочки волос — %.0f %%; оболочка есть, но прозрачна — %.0f %%; оболочка непрозрачна — %.0f %%" % (name, n * (OS / RES * 100) ** 2, 100 * nohit / len(idx), 100 * alow / len(idx), 100 * (len(idx) - nohit - alow) / len(idx)))
    from collections import Counter
    c = Counter((h[0], h[1], h[2]) for h in hits if (not h[3]) == name.startswith("волосы на изображении")); tot = max(1, sum(c.values()))
    print("      где на оболочке (азимут°, доля высоты от макушки 0…1, сторона): " + "; ".join("%+d°/%.1f/%s — %.0f%%" % (k[0], k[1], k[2], 100 * v / tot) for k, v in c.most_common(9)))
def mathutils_bary(p, ti):
    t = tris[ti]; a_, b_, c_ = HV[t[0]], HV[t[1]], HV[t[2]]; v0, v1, v2 = b_ - a_, c_ - a_, np.array(p) - a_; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01; v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den; return (1 - v - w, v, w)
analyse(ph & ~mh & ms, "волосы на изображении, на модели КОЖА")
analyse(ph & ~mh & ~ms, "волосы на изображении, на модели ФОН")
analyse(mh & ~ph & ps, "волосы на модели, на изображении КОЖА")
analyse(mh & ~ph & ~ps, "волосы на модели, на изображении ФОН/одежда")
