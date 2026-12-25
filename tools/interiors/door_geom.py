"""Почему створка задевает: точная сетка здания против полотна двери. python3 door_geom.py <папка glb> <имя>…  (<имя>.glb, <имя>_int.glb, <имя>_doors.glb)
Для каждой створки и угла 0…95° в обе стороны: какие материалы и с какой стороны (низ, верх, петля, ручка, лицо) входят в полотно 46 мм и на сколько."""
import sys, os, json, struct, math, collections, numpy as np
TY = {5120: 'i1', 5121: 'u1', 5122: 'i2', 5123: 'u2', 5125: 'u4', 5126: 'f4'}; CN = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
def glb(path):
    b = open(path, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); bn = b[20 + n + 8:]
    def acc(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; t = np.dtype(TY[a["componentType"]]); w = t.itemsize * CN[a["type"]]; s = v.get("byteStride", 0) or w; o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        x = np.lib.stride_tricks.as_strided(np.frombuffer(bn, 'u1', count=s * (a["count"] - 1) + w, offset=o), (a["count"], w), (s, 1)); return np.ascontiguousarray(x).view(t).reshape(-1, CN[a["type"]]).copy()
    def mat(n):
        if "matrix" in n: return np.array(n["matrix"], float).reshape(4, 4).T
        m = np.eye(4); x, y, z, w = n.get("rotation", [0, 0, 0, 1]); R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        m[:3, :3] = R * np.array(n.get("scale", [1, 1, 1])); m[:3, 3] = n.get("translation", [0, 0, 0]); return m
    out = []
    def walk(i, M):
        n = j["nodes"][i]; M = M @ mat(n)
        for p in j["meshes"][n["mesh"]]["primitives"] if "mesh" in n else []:
            P = acc(p["attributes"]["POSITION"]).astype(float); I = acc(p["indices"]).ravel().reshape(-1, 3) if "indices" in p else np.arange(len(P)).reshape(-1, 3); out.append((n.get("name", ""), j["materials"][p["material"]]["name"] if "material" in p else "", M, P, I))
        for c in n.get("children", []): walk(c, M)
    for r in j["scenes"][j.get("scene", 0)]["nodes"]: walk(r, np.eye(4))
    return out
def clip(poly, lo, hi):
    for a in range(3):
        for s, v in ((1, lo[a]), (-1, -hi[a])):
            q = []; n = len(poly)
            for i in range(n):
                p, r = poly[i], poly[(i + 1) % n]; dp, dr = s * p[a] - v, s * r[a] - v
                if dp >= 0: q.append(p)
                if dp * dr < 0: q.append(p + (r - p) * (dp / (dp - dr)))
            poly = q
            if not poly: return None
    return np.array(poly)
def check(D, name, step=5, tol=0.002):
    tri = []; mt = []
    for f in (name + ".glb", name + "_int.glb"):
        for _, m, M, P, I in glb(D + f) if os.path.exists(D + f) else []: Q = P @ M[:3, :3].T + M[:3, 3]; tri.append(Q[I]); mt += [m] * len(I)
    tri = np.concatenate(tri); mt = np.array(mt); a0, a1 = tri.min(1), tri.max(1); R = []; L = {}
    for nm, m, M, P, I in glb(D + name + "_doors.glb"): L.setdefault(nm, [M, []])[1].append(P)
    for nm, (M, ps) in L.items():
        A = np.concatenate(ps); lo, hi = A.min(0), A.max(0); u, n = (2, 0) if (hi - lo)[0] < (hi - lo)[2] else (0, 2); s = 1 if lo[u] + hi[u] > 0 else -1; o = M[:3, 3]; r = hi[u] - lo[u] + .3
        near = np.where((a0[:, 0] < o[0] + r) & (a1[:, 0] > o[0] - r) & (a0[:, 2] < o[2] + r) & (a1[:, 2] > o[2] - r) & (a0[:, 1] < o[1] + hi[1] + .05) & (a1[:, 1] > o[1] + lo[1] - .05))[0]; Mi = np.linalg.inv(M); T = tri[near] @ Mi[:3, :3].T + Mi[:3, 3]
        bl, bh = lo.copy(), hi.copy(); bl[n], bh[n] = -.023, .023; bl += tol; bh -= tol; ev = {}; lim = {1: 95, -1: 95}; who = {1: set(), -1: set()}
        # ручка-скоба: 90 мм от свободного края, выступает на 65 мм с обеих сторон
        fr = hi[u] if s > 0 else lo[u]; kl, kh = lo.copy(), hi.copy(); kl[u], kh[u] = sorted((fr - s * .076, fr - s * .104)); kl[n], kh[n] = -.063, .063; kl[1], kh[1] = .9, 1.25
        for sg in (1, -1):
            for k in np.arange(0, 95.1, step):
                c, sn = math.cos(-math.radians(k * sg)), math.sin(-math.radians(k * sg)); Q = T @ np.array([[c, 0, sn], [0, 1, 0], [-sn, 0, c]]).T
                for i in np.where((Q.min(1) < kh).all(1) & (Q.max(1) > kl).all(1))[0] if hi[1] > 1.3 else []:
                    if clip(list(Q[i]), kl, kh) is not None: ev.setdefault((mt[near[i]], "скоба"), [k, 0.0, k])[2] = k; lim[sg] = min(lim[sg], max(k - step, 0)); who[sg].add(mt[near[i]])
                for i in np.where((Q.min(1) < bh).all(1) & (Q.max(1) > bl).all(1))[0]:
                    p = clip(list(Q[i]), bl, bh)
                    if p is None: continue
                    e0, e1 = p[:, u].max() - bl[u], bh[u] - p[:, u].min(); dep = {"низ": p[:, 1].max() - bl[1], "верх": bh[1] - p[:, 1].min(), "петля": e0 if s > 0 else e1, "ручка": e1 if s > 0 else e0, "лицо": min(p[:, n].max() - bl[n], bh[n] - p[:, n].min())}
                    sd = min(dep, key=dep.get); e = ev.setdefault((mt[near[i]], sd), [k, 0.0, k]); e[1] = max(e[1], dep[sd]); e[0] = min(e[0], k); e[2] = max(e[2], k); lim[sg] = min(lim[sg], max(k - step, 0)); who[sg].add(mt[near[i]])
        R.append((nm, o, hi[u] - lo[u], ev, float(-lo[u] if s > 0 else hi[u]), float(lo[1]), lim, who))
    return R
if __name__ == "__main__":
    D = sys.argv[1].rstrip("/") + "/"; LIM = "--limits" in sys.argv      # --limits: записать <имя>_doors.json {створка: [предел +, предел −]} для AutoDoor
    for name in [a for a in sys.argv[2:] if a[0] != "-"]:
        R = check(D, name, 2.5 if LIM else 5)
        if LIM:
            json.dump({r[0]: [float(r[6][1]), float(r[6][-1])] for r in R if min(r[6].values()) < 95}, open(D + name + "_doors.json", "w"))
            for r in R:
                if min(r[6].values()) < 95: print("  %-9s ось (%.2f, %.2f, %.2f) шир. %.2f  +%.0f° %s | −%.0f° %s" % (r[0], *r[1], r[2], r[6][1], "/".join(sorted(r[7][1])), r[6][-1], "/".join(sorted(r[7][-1]))))
        print("== %s: створок %d, свободно %d" % (name, len(R), sum(not r[3] for r in R))); C = collections.Counter(); W = {}
        for nm, o, w, ev, pv, bt, lim, who in R:
            for k, (x0, d, x1) in ev.items(): C[k] += 1; e = W.setdefault(k, [999, 0, 0]); W[k] = [min(e[0], x0), max(e[1], d), max(e[2], x1)]
        for k, v in C.most_common(12): print("   %3d створок: %-20s %-6s углы %d…%d°, глубина до %.0f мм" % (v, *k, W[k][0], W[k][2], W[k][1] * 1000))
        print("   ось от края полотна, мм:", sorted({round(r[4] * 1000) for r in R}), "| низ полотна над осью, мм:", sorted({round(r[5] * 1000) for r in R}))
