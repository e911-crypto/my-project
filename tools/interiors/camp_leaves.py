"""Створки городка: распашные матовые двери кабин душа (добавляются в room_shower_*_doors.glb) и дверь выхода с остеклением (camp_exit_doors.glb).
python3 camp_leaves.py <исходные модели зданий> <папка вывода>. Ось петли — начало координат створки, полотно — вдоль +x."""
import sys, os, json, struct, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rlib import *
import rm_camp_san as C
IN, OUT = sys.argv[1:3]
MT = dict(alu=("bld_galv", (.62, .64, .66), .85, .4, 1), chrome=("bld_stainless", (.72, .73, .74), .9, .25, 1), frost=("bld_frost", (.71, .787, .787), 0, .55, .86), leaf=("bld_leaf_grey", (.30, .33, .36), 0, .45, 1), leaf2=("bld_leaf_edge", (.24, .27, .30), 0, .5, 1), black=("bld_black", (.03, .03, .03), 0, .6, 1), red=("bld_red", (.62, .05, .04), 0, .45, 1), glass=("bld_glass", (.7, .8, .8), 0, .05, .3), rubber_=("bld_seal", (.05, .05, .05), 0, .9, 1))
def rd(p): d = open(p, "rb").read(); n = struct.unpack("<I", d[12:16])[0]; return json.loads(d[20:20 + n]), bytearray(d[28 + n:])
def wr(p, j, b):
    b = bytes(b) + b"\0" * (-len(b) % 4); j["buffers"] = [{"byteLength": len(b)}]; t = json.dumps(j, ensure_ascii=False).encode(); t += b" " * (-len(t) % 4)
    open(p + ".tmp", "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(t) + len(b)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(b), b"BIN\0") + b); os.replace(p + ".tmp", p)
def acc(j, b, a, tgt):
    b += b"\0" * (-len(b) % 4); j["bufferViews"].append(dict(buffer=0, byteOffset=len(b), byteLength=a.nbytes, target=tgt)); ty = {1: "SCALAR", 3: "VEC3", 4: "VEC4"}[1 if a.ndim == 1 else a.shape[1]]; q = dict(bufferView=len(j["bufferViews"]) - 1, componentType=5125 if a.dtype == np.uint32 else 5126, count=len(a), type=ty)
    if ty == "VEC3": q["min"] = a.min(0).tolist(); q["max"] = a.max(0).tolist()
    b += a.tobytes(); j["accessors"].append(q); return len(j["accessors"]) - 1
def node(j, b, R, nm, pos):
    P, N, F, M = [], [], [], []; k = 0
    for c in R.items: P.append(c["P"]); N.append(c["N"]); F.append(c["F"].astype(int) + k); M.append(c["M"]); k += len(c["P"])
    P, N, F, M = map(np.concatenate, (P, N, F, M)); pr = []
    for i, m in enumerate(R.mats):
        f = F[M == i]
        if not len(f): continue
        u, inv = np.unique(f, return_inverse=True); n, c, me, ro, al = MT[m]; ix = next((x for x, q in enumerate(j["materials"]) if q["name"] == n), None)
        if ix is None: q = dict(name=n, doubleSided=al < 1, pbrMetallicRoughness=dict(baseColorFactor=[*c, al], metallicFactor=me, roughnessFactor=ro)); (q.update(alphaMode="BLEND") if al < 1 else None); j["materials"].append(q); ix = len(j["materials"]) - 1
        pr.append(dict(attributes=dict(POSITION=acc(j, b, P[u].astype('<f4'), 34962), NORMAL=acc(j, b, N[u].astype('<f4'), 34962), COLOR_0=acc(j, b, np.ones((len(u), 4), '<f4'), 34962)), indices=acc(j, b, inv.reshape(-1).astype('<u4'), 34963), material=ix))
    j["meshes"].append(dict(name=nm, primitives=pr)); j["nodes"].append(dict(name=nm, mesh=len(j["meshes"]) - 1, translation=[float(v) for v in pos])); j["scenes"][0]["nodes"].append(len(j["nodes"]) - 1); return sum(len(p) for p in F) and len(F)
def shower_leaf(w):
    R = Room(); R.item("створка"); h = 1.855; t = 0.011
    for a, b, c, d in ((0.004, w - 0.004, 0.0, 0.026), (0.004, w - 0.004, h - 0.026, h), (0.004, 0.028, 0.026, h - 0.026), (w - 0.028, w - 0.004, 0.026, h - 0.026)): R.e("alu", a, b, c, d, -t, t, 0.002)
    R.e("frost", 0.028, w - 0.028, 0.026, h - 0.026, -0.003, 0.003, 0); [R.cyl("chrome", (0.0, y - 0.035, 0.0), (0.0, y + 0.035, 0.0), 0.0065, 16) for y in (0.22, h - 0.22)]
    for s in (-1, 1): R.tube("chrome", [(w - 0.055, 0.86, s * 0.003), (w - 0.055, 0.86, s * 0.042), (w - 0.055, 1.06, s * 0.042), (w - 0.055, 1.06, s * 0.003)], 0.007, 14, bend=0.018)
    return R.done()
def exit_leaf():
    """Утеплённая дверь выхода 1,18 × 2,08 м: рама полотна, стеклопакет, штанга «антипаника» внутри (+z), ручка-скоба снаружи (−z), отбойник, доводчик."""
    R = Room(); R.item("полотно"); x0, x1, y0, y1 = -0.03, 1.15, 0.02, 2.10; gx0, gx1, gy0, gy1 = 0.31, 0.81, 1.15, 1.85; t = 0.023
    for a, b, c, d in ((x0, x1, y0, gy0), (x0, x1, gy1, y1), (x0, gx0, gy0, gy1), (gx1, x1, gy0, gy1)): R.e("leaf", a, b, c, d, -t, t, 0.0)
    for s in (-1, 1):
        q = sorted((s * t, s * (t + 0.004)))
        for a, b, c, d in ((gx0 - 0.03, gx1 + 0.03, gy0 - 0.03, gy0 + 0.004), (gx0 - 0.03, gx1 + 0.03, gy1 - 0.004, gy1 + 0.03), (gx0 - 0.03, gx0 + 0.004, gy0 + 0.004, gy1 - 0.004), (gx1 - 0.004, gx1 + 0.03, gy0 + 0.004, gy1 - 0.004)): R.e("leaf2", a, b, c, d, *q, 0.0015)
        R.e("alu", x0 + 0.03, x1 - 0.03, 0.06, 0.30, *sorted((s * t, s * (t + 0.0015))), 0.0005); [R.cyl("chrome", (x, y, s * (t + 0.0015)), (x, y, s * (t + 0.0032)), 0.005, 10) for x in (x0 + 0.06, 0.56, x1 - 0.06) for y in (0.085, 0.275)]
    R.e("glass", gx0, gx1, gy0, gy1, -0.012, 0.012, 0); [R.e("rubber_", a, b, c, d, -0.0135, 0.0135, 0) for a, b, c, d in ((gx0, gx1, gy0, gy0 + 0.008), (gx0, gx1, gy1 - 0.008, gy1), (gx0, gx0 + 0.008, gy0, gy1), (gx1 - 0.008, gx1, gy0, gy1))]
    R.item("штанга антипаника"); [R.box("black", (0.055, 0.12, 0.05), (x, 1.0, t + 0.025), b=0.006) for x in (0.10, 1.05)]; R.cyl("red", (0.12, 1.0, t + 0.062), (1.03, 1.0, t + 0.062), 0.0135, 20); [R.box("black", (0.03, 0.03, 0.05), (x, 1.0, t + 0.05), b=0.004) for x in (0.115, 1.035)]
    R.item("ручка наружная"); R.tube("chrome", [(1.05, 0.88, -t), (1.05, 0.88, -t - 0.055), (1.05, 1.18, -t - 0.055), (1.05, 1.18, -t)], 0.011, 16, bend=0.025); R.lathe("chrome", [(0.024, 0), (0.023, 0.006), (0, 0.007)], (1.05, 0.80, -t), 24, (-math.pi / 2, 0, 0)); R.item("доводчик"); R.box("alu", (0.24, 0.055, 0.045), (0.20, 2.0, t + 0.0225), b=0.005); R.item("петли"); [R.cyl("alu", (-0.03, y - 0.05, -t), (-0.03, y + 0.05, -t), 0.0085, 14) for y in (0.25, 1.05, 1.88)]
    return R.done()
import math
for s in ("m", "f"):
    j, b = rd(IN + "/room_shower_%s_doors.glb" % s); keep = [q for q in j["nodes"] if q["name"] == "dleaf_0"]; assert len(j["nodes"]) == 1, "створки уже добавлены: нужны исходные модели"; lim = {}
    for i, (h0, h1) in enumerate(C.DOORS["sh"]): n = node(j, b, shower_leaf(h1 - h0), "dleaf_%d" % (i + 1), (h0, C.F + 0.11, C.ZF)); lim["dleaf_%d" % (i + 1)] = [88.0, 0.0, 0.65]
    wr(OUT + "/room_shower_%s_doors.glb" % s, j, b); open(OUT + "/room_shower_%s_doors.json.tmp" % s, "w").write(json.dumps(lim)); os.replace(OUT + "/room_shower_%s_doors.json.tmp" % s, OUT + "/room_shower_%s_doors.json" % s); print("душ", s, "граней створки", n)
j = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(name="Scene", nodes=[])], nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[]); b = bytearray(); print("дверь выхода, граней", node(j, b, exit_leaf(), "dleaf_0", (0, 0, 0))); wr(OUT + "/camp_exit_doors.glb", j, b); open(OUT + "/camp_exit_doors.json", "w").write(json.dumps(dict(dleaf_0=[95.0, 0.0])))
