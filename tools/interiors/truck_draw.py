"""Чертёжные виды самосвала (линии кромок) из модели игры hd785/v2. python3 truck_draw.py <папка v2> <папка вывода>"""
import sys, json, struct, numpy as np, cv2
D, O = sys.argv[1], sys.argv[2]
def glb(n):
    b = open(f"{D}/hd785_v2_{n}.glb", "rb").read(); k = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + k]); B = b[28 + k:]; Vs, Fs, o = [], [], 0
    T = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}; C = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
    def acc(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; t = np.dtype(T[a["componentType"]]); c = C[a["type"]]; s = v.get("byteStride", t.itemsize * c); p = v.get("byteOffset", 0) + a.get("byteOffset", 0); r = np.lib.stride_tricks.as_strided(np.frombuffer(B, 'u1', offset=p), (a["count"], t.itemsize * c), (s, 1)).copy(); return r.view(t).reshape(-1, c)
    for m in j["meshes"]:
        for p in m["primitives"]: v = acc(p["attributes"]["POSITION"]).astype('f4'); Vs.append(v); Fs.append(acc(p["indices"]).reshape(-1, 3).astype('i8') + o); o += len(v)
    return np.concatenate(Vs), np.concatenate(Fs)
R = 1.345; W = [("wheel_front", 2.1625, 2.85), ("wheel_inner", 1.304, -2.10), ("wheel_outer", 2.196, -2.10)]; P = []
for n in ("chassis", "cabin_L1", "door_L1", "units_L2"): v, f = glb(n); P.append((v + ([2.74036, 0, 3.13696] if n[:4] == "door" else 0), f))
v, f = glb("body"); P.append((v + [0, 2.88, -2.64], f))
for n, x, z in W:
    v, f = glb(n)
    for s in (1, -1): q = v * ([1, 1, 1] if s > 0 else [-1, 1, -1]); P.append((q + [s * x, R, z], f))
o = 0; Vv = []; Ff = []
for v, f in P: Vv.append(v); Ff.append(f + o); o += len(v)
V = np.concatenate(Vv).astype('f4'); F = np.concatenate(Ff); print("граней", len(F), "габарит", V.min(0), V.max(0))
def view(name, ax, ay, az, S=2, ppm=190):
    """ax, ay — оси листа, az — к зрителю."""
    p = np.stack([V @ ax, V @ ay, V @ az], 1).astype('f4'); lo = p.min(0) - .05; hi = p.max(0) + .05; k = ppm * S; w, h = int((hi[0] - lo[0]) * k), int((hi[1] - lo[1]) * k); q = p.copy(); q[:, 0] = (p[:, 0] - lo[0]) * k; q[:, 1] = (hi[1] - p[:, 1]) * k
    Z = np.full(w * h, -1e9, 'f4'); I = np.full(w * h, -1, 'i8'); t = q[F]; n = np.cross(p[F[:, 1]] - p[F[:, 0]], p[F[:, 2]] - p[F[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); n[n[:, 2] < 0] *= -1
    base = np.arange(len(t))
    while True:                                                                    # длинные треугольники делятся по длинной стороне
        e = np.stack([np.abs(t[:, (k + 1) % 3, :2] - t[:, k, :2]).max(1) for k in range(3)], 1); L = e.argmax(1); big = e.max(1) > 40
        if not big.any(): break
        T = t[big]; k = L[big]; r = np.arange(len(T)); p0, p1, p2 = T[r, k], T[r, (k + 1) % 3], T[r, (k + 2) % 3]; m_ = (p0 + p1) / 2; t = np.concatenate([t[~big], np.stack([p0, m_, p2], 1), np.stack([m_, p1, p2], 1)]); base = np.concatenate([base[~big], base[big], base[big]])
    a = np.floor(t[:, :, :2].min(1)).astype(int); b = np.ceil(t[:, :, :2].max(1)).astype(int); s = (b - a).max(1) + 1; d = (t[:, 1, 0] - t[:, 0, 0]) * (t[:, 2, 1] - t[:, 0, 1]) - (t[:, 2, 0] - t[:, 0, 0]) * (t[:, 1, 1] - t[:, 0, 1]); g0 = 0
    for g in (2, 3, 4, 6, 8, 12, 16, 24, 32, 44):
        idx = np.nonzero((s > g0) & (s <= g) & (np.abs(d) > 1e-9))[0]; g0 = g; st = max(1, 2500000 // (g * g)); gx, gy = np.meshgrid(np.arange(g), np.arange(g))
        for c in range(0, len(idx), st):
            i = idx[c:c + st]; X = a[i, 0, None] + gx.ravel()[None]; Y = a[i, 1, None] + gy.ravel()[None]; x = X + .5 - t[i, 0, 0, None]; y = Y + .5 - t[i, 0, 1, None]; e1 = t[i, 1] - t[i, 0]; e2 = t[i, 2] - t[i, 0]
            u = (x * e2[:, 1, None] - y * e2[:, 0, None]) / d[i, None]; vv = (y * e1[:, 0, None] - x * e1[:, 1, None]) / d[i, None]; m = (u >= -1e-4) & (vv >= -1e-4) & (u + vv <= 1.0001) & (X >= 0) & (X < w) & (Y >= 0) & (Y < h); z = (t[i, 0, 2, None] + u * e1[:, 2, None] + vv * e2[:, 2, None])[m]; r = np.nonzero(m)[0]; pix = (Y * w + X)[m]
            k1 = z > Z[pix]; pix, z, r = pix[k1], z[k1], r[k1]; o_ = np.argsort(z, kind='stable'); Z[pix[o_]] = z[o_]; I[pix[o_]] = base[i[r[o_]]]
    Z = Z.reshape(h, w); I = I.reshape(h, w); N = np.where(I[..., None] >= 0, n[I], 0).astype('f4'); E = np.zeros((h, w), 'f4')
    for sh in ((0, 1), (1, 0)):
        dz = np.abs(Z - np.roll(Z, sh, (0, 1))); dn = np.where((I >= 0) & (np.roll(I, sh, (0, 1)) >= 0), 1 - (N * np.roll(N, sh, (0, 1))).sum(-1), 0); e = np.where(dz > .035, 1., np.where(dn > .22, .62, 0.)); E = np.maximum(E, e)
    sil = (I >= 0).astype('f4'); E = np.maximum(E, (cv2.dilate(sil, np.ones((5, 5))) - cv2.erode(sil, np.ones((3, 3)))) * 1.0); E = cv2.resize(E, (w // S, h // S), interpolation=cv2.INTER_AREA); E = np.clip(E * 1.7, 0, 1); sh = np.where(sil > 0, .86 + .14 * np.clip(N @ np.array([-.4, .65, .65], 'f4'), 0, 1), 1.); sh = cv2.resize(sh.astype('f4'), (w // S, h // S), interpolation=cv2.INTER_AREA)
    for sfx, ink, pap in (("", (60, 30, 20), None), ("_d", (235, 215, 150), (58, 40, 24))):
        im = (sh[..., None] * 255 * (1 - E[..., None]) + np.array(ink, 'f4') * E[..., None]) if pap is None else (np.array(pap, 'f4') * (1 - E[..., None]) + np.array(ink, 'f4') * E[..., None]); cv2.imwrite(f"{O}/{name}{sfx}.png", im.astype('u1'))
    print(name, w // S, h // S, lo, hi)
X, Y, Zz = np.eye(3, dtype='f4'); view("side", -Zz * -1, Y, -X * 1); view("front", -X * -1, Y, Zz)
