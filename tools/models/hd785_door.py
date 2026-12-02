"""Дверь кабины HD785 отдельным узлом (hd785_chassis.glb): в исходной модели дверь — часть стенки кабины (общие грани
боковины, рамки окна и обшивки). Треугольники в слое боковины (x 2,60–2,80) режутся по контуру двери (швы z 3,15 / 3,86,
низ — пол кабины y 3,21, верх — над окном y 4,45) отсечением Сазерленда — Ходжмана с интерполяцией нормалей, UV и цвета;
всё внутри контура (панель, стекло окна двери, рамка, обшивка изнутри) уходит в новую сетку узла «door», снаружи остаётся
в кузове — в стенке получается проём. Ручка двери — вертикальный поручень у переднего края (под рукой стоящего на проходе),
петли остаются на кабине. Ось петель: x 2,74, z 3,16 (оси модели) — в игре узел двери вращается вокруг неё.
Запуск: python3 hd785_door.py <путь к hd785_chassis.glb> (повторный запуск ничего не меняет — проверка по узлу door)."""
import sys, json, struct
import numpy as np
from scipy.spatial import cKDTree

Z0, Z1, Y0, Y1 = 3.155, 3.86, 3.205, 4.45
X0, X1 = 2.60, 2.80
KEEP = ("cab_hinge", "cab_glass_s.004")          # на кабине: петли, неподвижное стекло перед дверью
path = sys.argv[1]
b = open(path, "rb").read()
jl = struct.unpack_from("<I", b, 12)[0]; js = json.loads(b[20:20 + jl]); off = 20 + jl
bl = struct.unpack_from("<I", b, off)[0]; binb = bytearray(b[off + 8: off + 8 + bl])
if any(n.get("name") == "door" for n in js["nodes"]): print("уже применено"); sys.exit(0)
node = js["nodes"][0]; shift = np.array(node.get("translation", [0, 0, 0]), np.float64)
parts = json.load(open(path + ".parts.json")); byname = {e["name"]: e for e in parts}
allp = []; own = []
for k, e in enumerate(parts):
    a = np.array(e["pts"], np.float64).reshape(-1, 3); allp.append(a); own += [k] * len(a)
PT = cKDTree(np.concatenate(allp)); own = np.array(own)

CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
def acc(i):
    a = js["accessors"][i]; bv = js["bufferViews"][a["bufferView"]]; o = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    ct = CT[a["componentType"]]; nc = NC[a["type"]]
    assert bv.get("byteStride", nc * np.dtype(ct).itemsize) == nc * np.dtype(ct).itemsize
    arr = np.frombuffer(bytes(binb[o:o + a["count"] * nc * np.dtype(ct).itemsize]), ct).reshape(-1, nc)
    if a.get("normalized"): arr = arr.astype(np.float64) / np.iinfo(ct).max
    return arr.astype(np.float64)
def add_acc(arr, ctype, typ, target=None, minmax=False):
    global binb
    while len(binb) % 4: binb.append(0)
    raw = np.ascontiguousarray(arr.astype(CT[ctype])).tobytes()
    bv = {"buffer": 0, "byteOffset": len(binb), "byteLength": len(raw)}
    if target: bv["target"] = target
    binb += raw; js["bufferViews"].append(bv)
    a = {"bufferView": len(js["bufferViews"]) - 1, "componentType": ctype, "count": int(len(arr)), "type": typ}
    if minmax: a["min"] = [float(x) for x in arr.min(0)]; a["max"] = [float(x) for x in arr.max(0)]
    js["accessors"].append(a); return len(js["accessors"]) - 1

# предварительная правка деталей: ручка — вертикальный поручень у переднего края двери; надпись производителя — в пределах двери
def move_part(name, fn, P, done):
    q = np.array(byname[name]["pts"], np.float64).reshape(-1, 3); nq = fn(q.copy())
    for k, ids in enumerate(PT.query_ball_point(q, 2e-4)):
        for i in ids:
            if not done[i]: P[i] = nq[k]; done[i] = True
    byname[name]["pts"] = [round(float(x), 4) for x in nq.ravel()]
def handle_fn(q):
    c = q.mean(0); d = q - c
    r = np.c_[d[:, 0], d[:, 2], -d[:, 1]]            # поворот 90° вокруг x: вдоль z → вдоль y
    return r + np.array([c[0], 4.06, 3.80])
def decal_fn(q):
    c = q.mean(0); d = q - c
    return np.c_[q[:, 0], c[1] + d[:, 1] * 0.66, 3.50 + d[:, 2] * 0.66]

def clip(poly, axis, val, keep_less):
    out = []
    n = len(poly)
    for i in range(n):
        a = poly[i]; c = poly[(i + 1) % n]
        ia = (a[0][axis] <= val) if keep_less else (a[0][axis] >= val)
        ic = (c[0][axis] <= val) if keep_less else (c[0][axis] >= val)
        if ia: out.append(a)
        if ia != ic:
            t = (val - a[0][axis]) / (c[0][axis] - a[0][axis])
            out.append(tuple(x + (y - x) * t for x, y in zip(a, c)))
    return out

mesh = js["meshes"][node["mesh"]]
door_prims = []
stats = [0, 0]
for pr in mesh["primitives"]:
    at = pr["attributes"]; names = list(at.keys())
    A = {k: acc(at[k]) for k in names}
    A["POSITION"] = A["POSITION"] + shift
    if "handle_done" not in pr:
        done = np.zeros(len(A["POSITION"]), bool)
        P = A["POSITION"]
        T = cKDTree(P)
        for nm, fn in (("cab_handle", handle_fn), ("decals_maker.001", decal_fn)):
            q = np.array(byname[nm]["pts"], np.float64).reshape(-1, 3)
            if len(T.query_ball_point(q[:1], 2e-4)[0]) == 0: continue
            nq = fn(q.copy())
            for k, ids in enumerate(T.query_ball_point(q, 2e-4)):
                for i in ids:
                    if not done[i]: P[i] = nq[k]; done[i] = True
            byname[nm]["pts"] = [round(float(x), 4) for x in nq.ravel()]
    I = acc(pr["indices"]).astype(np.int64).reshape(-1, 3)
    P = A["POSITION"]
    body_tris = []; door_tris = []
    newv = {k: [] for k in names}
    nbase = len(P)
    def addv(vals):
        for k, v in zip(names, vals): newv[k].append(v)
        return nbase + len(newv[names[0]]) - 1
    keep_ids = set()
    for t, tri in enumerate(I):
        p3 = P[tri]
        c = p3.mean(0)
        if not (X0 <= p3[:, 0].min() and p3[:, 0].max() <= X1 and p3[:, 2].max() > Z0 and p3[:, 2].min() < Z1 and p3[:, 1].max() > Y0 and p3[:, 1].min() < Y1):
            body_tris.append(tri); continue
        _, ix = PT.query(p3); nms = {parts[own[j]]["name"] for j in ix}
        if any(n.startswith(KEEP) for n in nms) or not (np.abs(P[tri] - np.array(PT.data[ix])).max() < 3e-3 or True):
            body_tris.append(tri); continue
        if any(n.startswith(KEEP) for n in nms): body_tris.append(tri); continue
        poly = [tuple(A[k][v] for k in names) for v in tri]
        # внутри: z ∈ [Z0,Z1], y ∈ [Y0,Y1]; снаружи — 4 куска
        outs = []
        a = clip(poly, 2, Z0, True); outs.append(a)
        r = clip(poly, 2, Z0, False)
        outs.append(clip(r, 2, Z1, False)); r = clip(r, 2, Z1, True)
        outs.append(clip(r, 1, Y0, True)); r = clip(r, 1, Y0, False)
        outs.append(clip(r, 1, Y1, False)); r = clip(r, 1, Y1, True)
        def emit(pl, dst):
            if len(pl) < 3: return
            ids = [addv(v) for v in pl]
            for i in range(1, len(ids) - 1): dst.append([ids[0], ids[i], ids[i + 1]])
        for o in outs: emit(o, body_tris)
        emit(r, door_tris)
        stats[0] += 1
    if not door_tris and stats[0] == 0 and not newv[names[0]]:
        pass
    if newv[names[0]] or door_tris:
        for k in names:
            A[k] = np.concatenate([A[k], np.array(newv[k])]) if newv[k] else A[k]
        stats[1] += len(door_tris)
        P2 = A["POSITION"] - shift
        newat = {}
        for k in names:
            a0 = js["accessors"][at[k]]
            if k == "POSITION": newat[k] = add_acc(P2, 5126, "VEC3", 34962, True)
            elif k == "NORMAL":
                nn = A[k] / np.maximum(np.linalg.norm(A[k], axis=1, keepdims=True), 1e-9); newat[k] = add_acc(nn, 5126, "VEC3", 34962)
            else:
                v = A[k]
                if a0.get("normalized"):
                    newat[k] = add_acc(v, 5126, a0["type"], 34962)
                else: newat[k] = add_acc(v, a0["componentType"], a0["type"], 34962)
        pr["attributes"] = newat
        pr["indices"] = add_acc(np.array(body_tris, np.uint32).ravel(), 5125, "SCALAR", 34963)
        if door_tris:
            door_prims.append({"attributes": dict(newat), "indices": add_acc(np.array(door_tris, np.uint32).ravel(), 5125, "SCALAR", 34963), "material": pr.get("material", 0)})
    else:
        # без разрезов: могли сдвинуться вершины (ручка, надпись)
        P2 = A["POSITION"] - shift
        pr["attributes"]["POSITION"] = add_acc(P2, 5126, "VEC3", 34962, True)
print("разрезано треугольников:", stats[0], "в двери:", stats[1], "примитивов двери:", len(door_prims))
js["meshes"].append({"name": "door", "primitives": door_prims})
js["nodes"].append({"name": "door", "mesh": len(js["meshes"]) - 1, "translation": list(shift)})
for sc in js["scenes"]: sc["nodes"].append(len(js["nodes"]) - 1)
# уплотнение буфера: только используемые bufferView (старые массивы вершин и индексов разрезанных примитивов выбрасываются)
used = sorted({a["bufferView"] for a in js["accessors"] if "bufferView" in a} | {im["bufferView"] for im in js.get("images", []) if "bufferView" in im})
remap = {}; nb = bytearray(); nviews = []
for i in used:
    bv = dict(js["bufferViews"][i]); o = bv.get("byteOffset", 0)
    while len(nb) % 4: nb.append(0)
    data = binb[o:o + bv["byteLength"]]; bv["byteOffset"] = len(nb); nb += data
    remap[i] = len(nviews); nviews.append(bv)
js["bufferViews"] = nviews
for a in js["accessors"]:
    if "bufferView" in a: a["bufferView"] = remap[a["bufferView"]]
for im in js.get("images", []):
    if "bufferView" in im: im["bufferView"] = remap[im["bufferView"]]
used_acc = set()
for m in js["meshes"]:
    for pr in m["primitives"]:
        used_acc |= set(pr["attributes"].values()); used_acc.add(pr["indices"])
for k in ("animations", "skins"): assert not js.get(k)
amap = {}; nacc = []
for i, a in enumerate(js["accessors"]):
    if i in used_acc: amap[i] = len(nacc); nacc.append(a)
js["accessors"] = nacc
for m in js["meshes"]:
    for pr in m["primitives"]:
        pr["attributes"] = {k: amap[v] for k, v in pr["attributes"].items()}; pr["indices"] = amap[pr["indices"]]
used2 = sorted({a["bufferView"] for a in js["accessors"]} | {im["bufferView"] for im in js.get("images", []) if "bufferView" in im})
if len(used2) != len(js["bufferViews"]):   # повторное уплотнение после удаления лишних accessor
    remap = {}; nb2 = bytearray(); nviews = []
    for i in used2:
        bv = dict(js["bufferViews"][i]); o = bv["byteOffset"]
        while len(nb2) % 4: nb2.append(0)
        d = nb[o:o + bv["byteLength"]]; bv["byteOffset"] = len(nb2); nb2 += d; remap[i] = len(nviews); nviews.append(bv)
    js["bufferViews"] = nviews; nb = nb2
    for a in js["accessors"]: a["bufferView"] = remap[a["bufferView"]]
    for im in js.get("images", []):
        if "bufferView" in im: im["bufferView"] = remap[im["bufferView"]]
binb = nb
js["buffers"][0]["byteLength"] = len(binb)
jb = json.dumps(js, separators=(",", ":")).encode(); jb += b" " * ((4 - len(jb) % 4) % 4)
while len(binb) % 4: binb.append(0)
out = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(jb) + 8 + len(binb)) + struct.pack("<II", len(jb), 0x4E4F534A) + jb + struct.pack("<II", len(binb), 0x004E4942) + bytes(binb)
open(path, "wb").write(out)
json.dump(parts, open(path + ".parts.json", "w"), ensure_ascii=False)
print("сохранено", path, len(out))
