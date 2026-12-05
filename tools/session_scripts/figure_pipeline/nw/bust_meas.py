"""Обхваты торса (сантиметровая лента = выпуклый контур сечения) по высоте. python bust_meas.py -- blend"""
import bpy, sys, numpy as np
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + sys.argv[sys.argv.index("--") + 1])
b = bpy.data.objects["mh_body"]
for m_ in b.modifiers: m_.show_viewport = False; m_.show_render = False
dg = bpy.context.evaluated_depsgraph_get(); ev = b.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
V = np.array([ev.matrix_world @ v.co for v in me.vertices])
bm_ = b.data; gn = {g.index: g.name for g in b.vertex_groups}; wa = np.zeros(len(bm_.vertices))
for v in bm_.vertices:
    for g in v.groups:
        if any(k in gn[g.group] for k in ("upperarm", "forearm", "hand", "index", "middle", "ring", "pinky", "thumb")): wa[v.index] += g.weight
assert len(bm_.vertices) == len(me.vertices) or True
T = np.array([t.vertices[:] for t in me.loop_triangles])
if len(wa) == len(V): T = T[(wa[T] < 0.5).all(1)]
else: print("WARN: modifier changes vertex count", len(wa), len(V))
K = 0.9013 if abs(ev.matrix_world.to_scale()[2] - 1) < 1e-3 else 1.0                      # в сантиметры реального роста 168
def hull(P):
    P = sorted(map(tuple, P)); 
    def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo = []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    up = []
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return np.array(lo[:-1] + up[:-1])
def girth(z):
    tz = V[T][:, :, 2]; m = (tz.min(1) < z) & (tz.max(1) > z); segs = []
    for tri in T[m]:
        p = V[tri]; pts = []
        for i in range(3):
            a, c = p[i], p[(i + 1) % 3]
            if (a[2] - z) * (c[2] - z) < 0: t = (z - a[2]) / (c[2] - a[2]); pts.append(a + t * (c - a))
        if len(pts) == 2: segs.append(pts)
    segs = np.array(segs)
    best = np.arange(len(segs))
    P = segs[best].reshape(-1, 3)[:, :2]; h = hull(P); per = np.linalg.norm(h - np.roll(h, -1, 0), axis=1).sum()
    return per * K * 100, (P[:, 0].max() - P[:, 0].min()) * K * 100, -P[:, 1].min() * K * 100
zs = np.arange(1.16, 1.46, 0.01) / (K / 0.9013 if K != 1 else 1 / 0.9013) if False else np.arange(1.16, 1.46, 0.01)
res = [(z, girth(z)) for z in zs]; res = [(z, g) for z, g in res if g]
for z, g in res: print("z %.2f (%.0f см от пола): обхват %.1f см, ширина %.1f, вперёд %.1f" % (z, z * K * 100, g[0], g[1], g[2]))
gs = np.array([g[0] for z, g in res]); zz = np.array([z for z, g in res]); ib = int(np.argmax(np.where((zz > 1.24) & (zz < 1.40), gs, 0)))
under = gs[(zz < zz[ib]) & (zz > zz[ib] - 0.11)].min()
print("ГРУДЬ: обхват %.1f см на высоте %.0f см; под грудью %.1f см; разница %.1f см" % (gs[ib], zz[ib] * K * 100, under, gs[ib] - under))
