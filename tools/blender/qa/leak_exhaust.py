"""Проверка герметичности секций коллектора: вокселизация 0.8 мм, заглушки на штатные отверстия, заливка снаружи."""
import sys, os, math
sys.path.insert(0, "/home/user/my-project/tools/blender")
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage as nd
bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"])
import hd785_exhaust as E, hd785_head as HH, hd785_block as HB
H = float(os.environ.get("VOX", "0.0008"))
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

def geo(s):
    q = sorted(HH.EX_X + s * i * HB.PITCH for i in range(6)); ma, mb = (q[1]+q[2])/2, (q[3]+q[4])/2
    f = -s; um = (q[2]+q[3])/2; up = um - f*0.020
    if s > 0:
        ca, sa = math.cos(HB.ALPHA), math.sin(HB.ALPHA); nu, hv = Vector((0, ca, -sa)), Vector((0, sa, ca))
    else: nu, hv = E.N_UP, E.H_VEC
    P3 = lambda u, d: Vector((u, E.YC, E._zd(d)))
    ax0 = P3(up, E.D_C); at = lambda w, h, z: ax0 + X*(f*w) + nu*h + hv*z
    po = P3(0.0, E.D_C) + nu*E.H_PAD; pp = at(E.NA-0.004, E.H_PAD-0.025, 0.0); dp = X*f
    sdir = (nu*0.8 + hv*0.6).normalized(); ps = [at(w, E.H_PAD-0.015, -0.012) for w in (0.022, -0.023)]
    return dict(q=q, ma=ma, mb=mb, um=um, up=up, nu=nu, hv=hv, po=po, pp=pp, dp=dp, sdir=sdir, ps=ps, P3=P3)

def caps(name, g, C):
    """C: (N,3) координаты вокселей; вернуть маску заглушек."""
    x, y, z = C[:, 0], C[:, 1], C[:, 2]
    zc = E._zd(E.D_C); rad = np.hypot(y - E.YC, z - zc)
    m = np.zeros(len(C), bool)
    face = E.ZE - E.T_G
    def port(c):
        return (np.abs(z - face) < 0.003) & (np.abs(x - c) < E.FU + 0.002) & (np.abs(y - E.YC) < E.FV + 0.002)
    def cyl(p0, d, t0, t1, r):
        p0 = np.array(p0); d = np.array(d); v = C - p0; t = v @ d; rr = np.linalg.norm(v - np.outer(t, d), axis=1)
        return (t > t0) & (t < t1) & (rr < r)
    q = g["q"]
    if "center" in name:
        m |= (np.abs(x - g["ma"]) < 0.003) & (rad < E.R_BELL + 0.002)
        m |= (np.abs(x - g["mb"]) < 0.003) & (rad < E.R_BELL + 0.002)
        m |= port(q[2]) | port(q[3])
        po, nu, hv = np.array(g["po"]), np.array(g["nu"]), np.array(g["hv"])
        a = (C - po) @ nu; b = (C - po) @ hv
        m |= (np.abs(a - E.T_PAD) < 0.003) & (np.abs(x - g["up"]) < E.PU + 0.002) & (np.abs(b) < E.PV + 0.002)
        m |= cyl(g["pp"], g["dp"], 0.003, 0.013, 0.0095)
        for p in g["ps"]:
            m |= cyl(p, -g["sdir"], 0.015, 0.026, 0.0078)
    else:
        if "end4" in name: qa, qb, mm = q[1], q[0], g["ma"]
        else: qa, qb, mm = q[4], q[5], g["mb"]
        e = 1.0 if qb > qa else -1.0
        nose = mm - e * E.L_IN
        m |= (np.abs(x - nose) < 0.003) & (rad < E.R_SPG + 0.002)
        m |= port(qa) | port(qb)
    return m

for o in bpy.data.objects:
    if o.type != 'MESH' or not o.name.startswith("exhaust_manifold"): continue
    if os.environ.get("ONLY") and os.environ["ONLY"] not in o.name: continue
    s = 1 if ("_rh" in o.name or (o.matrix_world.translation.z if False else 0)) else None
    # ряд — по знаку местной z головки: определяем по матрице (R.H. у ряда +z двигателя -> в Blender -y)
    s = 1 if o.matrix_world.translation.y < 0 or "_rh" in o.name else -1
    if "_lh" in o.name: s = -1
    V = [Vector((v.co.x, v.co.z, -v.co.y)) for v in o.data.vertices]          # местные оси ряда
    bvh = BVHTree.FromPolygons(V, [p.vertices[:] for p in o.data.polygons])
    A = np.array([tuple(v) for v in V]); lo = A.min(0) - 0.004; hi = A.max(0) + 0.004
    n = np.ceil((hi - lo) / H).astype(int)
    solid = np.zeros(n, bool)
    xs = lo[0] + (np.arange(n[0]) + 0.5) * H
    for j in range(n[1]):
        yy = lo[1] + (j + 0.5) * H + 1.3e-6
        for k in range(n[2]):
            zz = lo[2] + (k + 0.5) * H + 0.7e-6
            o0 = Vector((lo[0] - 0.01, yy, zz)); hits = []
            while True:
                loc, nrm, idx, dist = bvh.ray_cast(o0, X)
                if loc is None: break
                hits.append(loc.x); o0 = Vector((loc.x + 1e-6, yy, zz))
            if len(hits) % 2: hits = hits[:-1]
            for a_, b_ in zip(hits[0::2], hits[1::2]):
                i0 = int(np.ceil((a_ - lo[0]) / H - 0.5)); i1 = int(np.floor((b_ - lo[0]) / H - 0.5))
                if i1 >= i0: solid[max(i0, 0):i1 + 1, j, k] = True
    # проверка ориентации: парность могла сбиться — сравним объём
    vol = solid.sum() * H**3
    I = np.indices(n).reshape(3, -1).T; C = lo + (I + 0.5) * H
    g = geo(s)
    cap = caps(o.name, g, C).reshape(n)
    full = solid | cap
    void = ~full
    lab, nl = nd.label(void)
    border = set(np.unique(np.concatenate([lab[0].ravel(), lab[-1].ravel(), lab[:, 0].ravel(), lab[:, -1].ravel(), lab[:, :, 0].ravel(), lab[:, :, -1].ravel()]))) - {0}
    # затравка — ось трубы под окном
    if "center" in o.name: sx = g["um"]
    elif "end4" in o.name: sx = g["q"][1]
    else: sx = g["q"][4]
    sp = np.array([sx, E.YC, E._zd(E.D_C)]); si = tuple(((sp - lo) / H).astype(int))
    sl = lab[si]
    cav = lab == sl
    print("PART", o.name.split("@")[0], "s", s, "vol_cm3 %.0f" % (vol * 1e6), "mesh_vol %.0f" % (HB._vol(o) * 1e6), "seed_label", sl, "cavity_vox", int(cav.sum()), "LEAK" if sl in border else "SEALED")
    if sl in border and sl != 0:
        # путь от затравки наружу: послойное расширение
        dist = np.full(n, -1, np.int32); dist[si] = 0; fr = np.zeros(n, bool); fr[si] = True; vis = fr.copy(); st = 0
        bmask = np.zeros(n, bool); bmask[0] = bmask[-1] = True; bmask[:, 0] = bmask[:, -1] = True; bmask[:, :, 0] = bmask[:, :, -1] = True
        while True:
            st += 1
            fr = nd.binary_dilation(fr) & void & ~vis
            if not fr.any(): break
            vis |= fr; dist[fr] = st
            if (fr & bmask).any(): break
        cur = tuple(np.argwhere(fr & bmask)[0]); path = [cur]
        while dist[cur] > 0:
            best = None
            for d in [(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if (a, b, c) != (0, 0, 0)]:
                nb = tuple(np.add(cur, d))
                if all(0 <= nb[i] < n[i] for i in range(3)) and dist[nb] == dist[cur] - 1: best = nb; break
            cur = best; path.append(cur)
        path = path[::-1]
        # место выхода: первый воксель пути, у которого рядом (±3 мм) нет полости стенки... печатаем точки пути, где соседи — твёрдое тело
        P = [lo + (np.array(p) + 0.5) * H for p in path]
        narrow = []
        for p, pt in zip(path, P):
            sl_ = tuple(slice(max(0, p[i] - 2), p[i] + 3) for i in range(3))
            if full[sl_].mean() > 0.55: narrow.append(pt)
        print("  path_len", len(path), "path (every 6th):")
        for p, pt in list(zip(path, P))[::6]:
            print("   x=%.4f y=%.4f z=%.4f depth=%.4f solid_nb=%.2f" % (pt[0], pt[1], pt[2], E.ZE - pt[2], full[tuple(slice(max(0, p[i] - 2), p[i] + 3) for i in range(3))].mean()))
        print("  narrow:")
        for pt in narrow[:: max(1, len(narrow) // 12)]:
            print("   x=%.4f y=%.4f z=%.4f  du_from_q=%s depth=%.4f" % (pt[0], pt[1], pt[2], [round(pt[0] - c, 4) for c in g["q"]], E.ZE - pt[2]))
