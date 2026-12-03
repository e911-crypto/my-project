"""3D-брови по фото: волоски бровей (корень, направление роста, нормаль кожи, длина, цвет) для головы <id>.
Форма брови — по ориентирам лица (MediaPipe, landmarks.json), густота — по темноте волосков на фото; точка на фото
переводится на 3D-поверхность сетки лица через её развёртку (UV = координаты фото). Направление: у переносицы — вверх,
дальше — вдоль брови к виску, у верхнего края — чуть вниз, у нижнего — чуть вверх (волоски сходятся к середине).
Выход: game/assets/heads/<id>_brows.json (рядом с фото — в git не попадает).
Запуск: python3 brows_3d.py <id> <landmarks.json>"""
import sys, json, struct, numpy as np
from PIL import Image, ImageDraw, ImageFilter
hid, lmp = sys.argv[1], sys.argv[2]
ROOT = __file__.rsplit("/tools/", 1)[0] + "/game/assets/heads/"
d = json.load(open(lmp))[hid]; lm = np.array(d["lm"])
x0, x1 = lm[:468, 0].min(), lm[:468, 0].max(); y0, y1 = lm[:468, 1].min(), lm[:468, 1].max()
mx, my = (x1 - x0) * 0.2, (y1 - y0) * 0.2
bx0, bx1 = max(0, x0 - mx), min(1, x1 + mx); by0, by1 = max(0, y0 - my), min(1, y1 + my)
im = Image.open(ROOT + "%s_%s_photo.jpg" % (hid, hid)).convert("RGB"); W, H = im.size
L = np.stack([(lm[:, 0] - bx0) / (bx1 - bx0) * W, (lm[:, 1] - by0) / (by1 - by0) * H], 1)
# сетка лица из GLB
b = open(ROOT + hid + ".glb", "rb").read(); jl = struct.unpack_from("<I", b, 12)[0]; js = json.loads(b[20:20 + jl]); binb = b[20 + jl + 8:]
def acc(i):
    a = js["accessors"][i]; bv = js["bufferViews"][a["bufferView"]]; o = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    n = {"VEC3": 3, "VEC2": 2, "SCALAR": 1, "VEC4": 4}[a["type"]]
    dt = {5126: np.float32, 5123: np.uint16, 5125: np.uint32}[a["componentType"]]
    return np.frombuffer(binb[o:o + a["count"] * n * np.dtype(dt).itemsize], dt).reshape(-1, n).astype(np.float64)
face = [n for n in js["nodes"] if n.get("name") == "face"][0]; pr = js["meshes"][face["mesh"]]["primitives"][0]
P = acc(pr["attributes"]["POSITION"]); UV = acc(pr["attributes"]["TEXCOORD_0"]); I = acc(pr["indices"]).astype(int).reshape(-1, 3)
NRM = acc(pr["attributes"]["NORMAL"])
A, B, C = UV[I[:, 0]], UV[I[:, 1]], UV[I[:, 2]]
def to3d(uv):
    v0 = B - A; v1 = C - A; v2 = uv[None, :] - A
    d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
    den = d00 * d11 - d01 * d01; den[np.abs(den) < 1e-14] = 1e-14
    v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den; u = 1 - v - w
    ok = (u >= -1e-6) & (v >= -1e-6) & (w >= -1e-6)
    if not ok.any(): return None
    k = np.nonzero(ok)[0]
    if DBG: print("  кандидаты", [(int(q), np.round(P[I[q]].mean(0), 3).tolist()) for q in k[:6]])
    k = k[np.argmax(P[I[k]].mean(1)[:, 2])]          # передняя поверхность
    bc = np.array([u[k], v[k], w[k]])
    return P[I[k]].T @ bc, NRM[I[k]].T @ bc
# проверка соответствия: центр радужки на фото → 3D (должен быть у глаза)
DBG = True
chk = to3d(np.array([L[468, 0] / W, L[468, 1] / H]))
print("радужка 468 →", None if chk is None else np.round(chk[0], 4)); DBG = False
a = np.asarray(im).astype(np.float32) / 255; lum = a @ np.array([.299, .587, .114])
rng = np.random.default_rng(3)
BROWS = {"R": ([70, 63, 105, 66, 107], [46, 53, 52, 65, 55]), "L": ([300, 293, 334, 296, 336], [276, 283, 282, 295, 285])}
out = {"hairs": []}
for side, (up, lo) in BROWS.items():
    ext_u = L[up[0]] + (L[up[0]] - L[up[1]]) * 0.55; ext_l = L[lo[0]] + (L[lo[0]] - L[lo[1]]) * 0.45   # хвост брови к виску
    poly = [tuple(ext_u)] + [tuple(L[i]) for i in up] + [tuple(L[i]) for i in lo[::-1]] + [tuple(ext_l)]
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).polygon(poly, fill=255)
    m = np.asarray(m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2))).astype(np.float32) / 255
    ys, xs = np.nonzero(m > 0.05)
    skin = np.median(lum[(m < 0.02) & (np.abs(np.arange(H)[:, None] - ys.mean()) < 25) & (np.abs(np.arange(W)[None, :] - xs.mean()) < 40)])
    upc = L[up]; loc = L[lo]
    inner = (upc[-1] + loc[-1]) / 2; outer = (upc[0] + loc[0]) / 2        # 107/55 — у переносицы, 70/46 — у виска
    axis = outer - inner; alen = np.linalg.norm(axis); axis /= alen
    nrm2 = np.array([axis[1], -axis[0]]);
    if nrm2[1] > 0: nrm2 = -nrm2                                           # «вверх» на фото (y вниз)
    cnt = 0; tries = 0
    while cnt < 700 and tries < 60000:
        tries += 1
        px = rng.uniform(xs.min(), xs.max()); py = rng.uniform(ys.min(), ys.max())
        mv = m[int(py), int(px)]
        if mv < 0.1: continue
        dark = np.clip((skin - lum[int(py), int(px)]) / 0.16, 0, 1)
        if rng.random() > mv * (0.25 + 0.75 * dark): continue
        t = np.clip(np.dot(np.array([px, py]) - inner, axis) / alen, 0, 1)    # 0 — у переносицы, 1 — у виска
        across = np.dot(np.array([px, py]) - inner, nrm2)
        mid = np.interp(t, [0, 1], [0, 0])
        dirp = axis * (0.35 + 0.65 * min(1, t / 0.35)) + nrm2 * (1.0 - min(1, t / 0.35)) * 1.2   # у переносицы — вверх
        dirp += -nrm2 * np.clip(across / 9.0, -1, 1) * 0.35 * min(1, t / 0.3)                  # к середине брови
        dirp /= np.linalg.norm(dirp)
        p0 = to3d(np.array([px / W, py / H])); p1 = to3d(np.array([(px + dirp[0] * 3) / W, (py + dirp[1] * 3) / H]))
        if p0 is None or p1 is None: continue
        if p0[0][1] < 0.01 or np.linalg.norm(p1[0] - p0[0]) > 0.004: continue       # не та поверхность (подбородок под той же развёрткой)
        d3 = p1[0] - p0[0]; n3 = p0[1] / np.linalg.norm(p0[1]); d3 = d3 - n3 * np.dot(d3, n3); d3 /= max(np.linalg.norm(d3), 1e-9)
        col = a[int(py), int(px)]
        out["hairs"].append({"p": np.round(p0[0], 5).tolist(), "d": np.round(d3, 4).tolist(), "n": np.round(n3, 4).tolist(),
            "len": round(float((0.0045 + 0.003 * np.sin(np.pi * t)) * rng.uniform(0.8, 1.1)), 5), "t": round(float(t), 3),
            "c": np.round(col, 3).tolist(), "dark": round(float(dark), 2)})
        cnt += 1
    print(side, "волосков", cnt)
json.dump(out, open(ROOT + hid + "_brows.json", "w"))
print("сохранено", ROOT + hid + "_brows.json")
