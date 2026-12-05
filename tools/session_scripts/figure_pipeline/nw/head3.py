"""Голова фигуры: лицо с фото (сетка + текстура) на голове основы тела; форма головы подгоняется под лицо.
Объёмные брови и ресницы — отдельными волосками (кривые)."""
import bpy, bmesh, json, math, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
D = json.load(open(S + "nw/lm.json")); lm = np.array(D["lm"]); IW, IH = D["w"], D["h"]
V0 = np.load(S + "nw/face_V478.npy")
V0o = V0.copy()
# форма бровей в анфас как на фото (линия глаз горизонтально): поправка dz(X) из nw/brow_fit.py; двигается сетка (текстура) и волоски
def sm(a): a = np.clip(a, 0, 1); return a * a * (3 - 2 * a)
_BD = json.load(open(S + "nw/brow_dz.json")); _IP = 0.0616
def _brow_warp(V):
    out = np.array(V, float).copy(); x = out[:, 0] / _IP; z = out[:, 2]
    for b in _BD.values():
        X = np.array(b["X"]); dz = np.array(b["dz"]); h = np.array(b["h"])
        dzv = np.interp(x, X, dz) * _IP; zm = np.interp(x, X, h - dz) * _IP
        dd = z - zm; w = np.exp(-(dd / np.where(dd < 0, 0.0055, 0.011)) ** 2)
        ox = np.maximum(np.maximum(X[0] - x, x - X[-1]), 0) * _IP
        out[:, 2] += w * sm(1 - ox / 0.006) * dzv
    return out
V0 = _brow_warp(V0)
E = json.load(open(S + "landmarks.json"))["_tess"]
nb = {}
for a, b in E: nb.setdefault(a, set()).add(b); nb.setdefault(b, set()).add(a)
tris = sorted({(a, b, c) for a in nb for b in nb[a] if b > a for c in nb[a] & nb[b] if c > b})
def sm(a): a = np.clip(a, 0, 1); return a * a * (3 - 2 * a)
bpy.ops.wm.open_mainfile(filepath=S + "nw/body0.blend")
body = bpy.data.objects["mh_body"]
for m in list(body.modifiers): body.modifiers.remove(m)
mwb = body.matrix_world.copy(); body.parent = None; body.matrix_world = mwb
for o in list(bpy.data.objects):
    if o.type == 'ARMATURE': bpy.data.objects.remove(o)
eL, eR = Vector(body["eyeL"]), Vector(body["eyeR"])
s = (eL - eR).length / 0.0616
me = body.data
co = np.array([v.co[:] for v in me.vertices]); polys = [p.vertices[:] for p in me.polygons]
bvh0 = BVHTree.FromPolygons(co.tolist(), polys)
T = np.array([0.0, -0.144, 1.74])
# глубина: лицо с фото — на поверхность лица основы (медиана по лбу, щекам, переносице)
sel = [10, 151, 9, 8, 168, 6, 50, 280, 205, 425, 116, 345, 67, 297, 109, 338, 36, 266]
dy = []
for i in sel:
    p = s * V0[i] + T; hit = bvh0.ray_cast(Vector((p[0], -1.0, p[2])), Vector((0, 1, 0)))
    if hit[0] is not None: dy.append(hit[0].y - p[1])
T[1] += float(np.median(dy)); print("scale %.3f, depth shift %.4f, T" % (s, np.median(dy)), T.round(4))
Pf = s * V0 + T
C = np.array([0.0, T[1] + 0.088 * s, 1.745])
def radial(bvh, p, r=0.25):
    d = p - C; d /= np.linalg.norm(d)
    hit = bvh.ray_cast(Vector(C + d * r), Vector(-d))
    return (np.array(hit[0]), np.array(hit[1])) if hit[0] is not None else (None, None)
# ---- подгонка головы основы под лицо: смещения по 468 точкам, гладко затухают к затылку и шее
hv = np.nonzero(co[:, 2] > 1.45)[0]
_OV = [10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
for it_ in range(5):                                  # проход 0 — всё лицо (плавно); далее — только овал: поверхность головы приходит точно к краю лица, без ступеньки
    bv_ = BVHTree.FromPolygons(co.tolist(), polys); Q = []; Dv = []
    for i in (range(468) if it_ == 0 else _OV):
        q, _ = radial(bv_, Pf[i])
        if q is not None and np.linalg.norm(Pf[i] - q) < 0.02: Q.append(q); Dv.append(Pf[i] - q)
    Q = np.array(Q); Dv = np.array(Dv); nd = np.linalg.norm(Dv, axis=1)
    print("fit %d (%d pts) offsets mm: mean %.1f, p90 %.1f, max %.1f" % (it_, len(Q), nd.mean() * 1e3, np.percentile(nd, 90) * 1e3, nd.max() * 1e3))
    SIG = 0.020 if it_ == 0 else 0.014
    d2 = ((co[hv][:, None, :] - Q[None]) ** 2).sum(-1); Wt = np.exp(-d2 / (2 * SIG * SIG))
    co[hv] += (Wt @ Dv) / (Wt.sum(1, keepdims=True) + (2.0 if it_ == 0 else 0.35))
bvhw = BVHTree.FromPolygons(co.tolist(), polys)
# ================= лицо: 468 точек, глаза и рот открыты (подвижные), «юбка» по голове
T3 = [t for t in tris if max(t) < 468]
ecount = {}
for t in T3:
    for a, b in ((t[0], t[1]), (t[1], t[2]), (t[0], t[2])): ecount[(min(a, b), max(a, b))] = ecount.get((min(a, b), max(a, b)), 0) + 1
def trace(edges):
    adj = {}
    for a, b in edges: adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    loops = []; seen = set()
    for st in adj:
        if st in seen: continue
        lp = [st]; seen.add(st); cur = st
        while True:
            nx = [n for n in adj[cur] if n not in seen]
            if not nx: break
            cur = nx[0]; lp.append(cur); seen.add(cur)
        loops.append(lp)
    return sorted(loops, key=len, reverse=True)
loops = trace([e for e, c in ecount.items() if c == 1]); print("boundary loops", [len(l) for l in loops])
oval = loops[0]; mouth_lp = loops[1]; eye_lps = loops[2:4]
R_EYE = 0.0135 * s
verts = [Pf[i].copy() for i in range(468)]; uvs = [(lm[i, 0], 1 - lm[i, 1]) for i in range(468)]; rr = [0.0] * 468
faces = [(tuple(t), 0) for t in T3]
EYES = []
for lp in eye_lps:
    Pl = np.array([Pf[i] for i in lp]); oc = Pl.mean(0)
    rad2 = R_EYE ** 2 - (Pl[:, 0] - oc[0]) ** 2 - (Pl[:, 2] - oc[2]) ** 2; ok = rad2 > (0.55 * R_EYE) ** 2
    c = np.array([oc[0], float(np.median(Pl[ok, 1] + np.sqrt(rad2[ok]))) + 0.0004, oc[2]])
    ic = min((468, 473), key=lambda k: np.linalg.norm(Pf[k] - oc))
    rir = float(np.mean([np.linalg.norm(Pf[ic + k] - Pf[ic]) for k in range(1, 5)]))
    ci = len(verts); verts.append(oc + np.array([0, 0.007 * s, 0])); uvs.append((lm[ic, 0], 1 - lm[ic, 1])); rr.append(0.0)
    for a, b in zip(lp, lp[1:] + lp[:1]): faces.append(((a, b, ci), 1))
    EYES.append({"c": c, "ic": ic, "rir": rir, "oc": oc, "fan": ci, "lp": list(lp)}); print("eye centre", c.round(4), "iris r mm %.1f" % (rir * 1e3))
mcen = np.mean([Pf[i] for i in mouth_lp], 0)
MFAN = len(verts); verts.append(mcen + np.array([0, 0.016 * s, 0])); uvs.append((float(np.mean([lm[i, 0] for i in mouth_lp])), 1 - float(np.mean([lm[i, 1] for i in mouth_lp])))); rr.append(0.0)
for a, b in zip(mouth_lp, mouth_lp[1:] + mouth_lp[:1]): faces.append(((a, b, MFAN), 2))
def out_of_eye(P, idx=None):
    """Веки не заходят в глазное яблоко: точки внутри сферы выталкиваются на её поверхность."""
    for e in EYES:
        d = P - e["c"]; n = np.linalg.norm(d, axis=1); m = (n < R_EYE + 0.0004) & (P[:, 1] < e["c"][1])
        if idx is not None: m &= idx
        P[m] = e["c"] + d[m] / n[m, None] * (R_EYE + 0.0004)
    return P
VC = np.array(verts); VC[:468] = out_of_eye(VC[:468].copy()); verts = [v for v in VC]
A, *_ = np.linalg.lstsq(np.c_[V0o[:468], np.ones(468)], lm[:468, :2], rcond=None)
cen = np.mean([Pf[i] for i in oval], 0)
ring_prev = list(oval); NR = 3; RING = {}
for k in range(1, NR + 1):
    ring = []
    for i in oval:
        o = Pf[i] - cen; o[1] = 0; o /= np.linalg.norm(o)
        g = Pf[i] + o * 0.012 * s * k
        q, n = radial(bvhw, g)
        if q is None: q = g; n = (g - C) / np.linalg.norm(g - C)
        if np.dot(n, q - C) < 0: n = -n
        p = q + n * 0.0012
        uv = np.r_[(p - T) / s, 1.0] @ A
        RING[len(verts)] = (i, k); ring.append(len(verts)); verts.append(p); uvs.append((uv[0], 1 - uv[1])); rr.append(k / NR)
    n_ = len(oval)
    for j in range(n_):
        a, b = ring_prev[j], ring_prev[(j + 1) % n_]; c_, d_ = ring[(j + 1) % n_], ring[j]
        faces.append(((a, b, c_), 0)); faces.append(((a, c_, d_), 0))
    ring_prev = ring
VC = np.array(verts); NV = len(VC)
PAIRS = [([246, 161, 160, 159, 158, 157, 173], [7, 163, 144, 145, 153, 154, 155], [247, 30, 29, 27, 28, 56, 190]),
         ([466, 388, 387, 386, 385, 384, 398], [249, 390, 373, 374, 380, 381, 382], [467, 260, 259, 257, 258, 286, 414])]
# ---- сетка
bm = bmesh.new(); bv = [bm.verts.new(v) for v in VC]
for f, mi_ in faces:
    try: fc = bm.faces.new([bv[i] for i in f]); fc.material_index = mi_
    except ValueError: pass
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.verts.ensure_lookup_table(); bm.normal_update()
if bm.verts[1].normal.y > 0:
    for f in bm.faces: f.normal_flip()
uvl = bm.loops.layers.uv.verify(); dl = bm.verts.layers.deform.verify()
for f in bm.faces:
    f.smooth = True
    for l in f.loops: l[uvl].uv = uvs[l.vert.index]
for v in bm.verts: v[dl][0] = rr[v.index]
fme = bpy.data.meshes.new("face"); bm.to_mesh(fme); bm.free()
face = bpy.data.objects.new("face", fme); bpy.context.scene.collection.objects.link(face); face.vertex_groups.new(name="skirt")
for _ in range(3): fme.materials.append(None)
sub = face.modifiers.new("sub", "SUBSURF"); sub.levels = 2; sub.render_levels = 2
def dense():
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); ev = face.evaluated_get(dg); m = ev.to_mesh()
    a = np.array([v.co[:] for v in m.vertices]); ev.to_mesh_clear(); return a
def setc(P):
    for v, p in zip(fme.vertices, P): v.co = p
    fme.update()
B0 = dense()                                    # веки: как на фото — верхнее прикрывает верх радужки (спокойный взгляд, не «распахнутый»)
for U1, L1, U2 in PAIRS:
    e = min(EYES, key=lambda e: abs(e["c"][0] - VC[U1[3]][0])); c = e["c"]; rir = e["rir"]
    top = B0[U1[3]][2] - c[2]; bot = c[2] - B0[L1[3]][2]; fu = min(1.0, 0.60 * rir / top); fl = min(1.0, 0.90 * rir / bot)
    print("lid open mm: top %.1f bottom %.1f -> scale %.2f %.2f" % (top * 1e3, bot * 1e3, fu, fl))
    for u1, u2 in zip(U1, U2):
        dz = (VC[u1][2] - c[2]) * (1 - fu); VC[u1][2] -= dz; VC[u2][2] -= 0.5 * dz
    for l1 in L1: VC[l1][2] = c[2] - (c[2] - VC[l1][2]) * fl
VC[:468] = out_of_eye(VC[:468].copy())
KB = VC.copy()
for U1, L1, U2 in PAIRS:
    for u1, l1, u2 in zip(U1, L1, U2):
        KB[u2] = VC[u2] + 0.5 * (VC[l1] - VC[u1]); KB[u1] = VC[l1] + np.array([0, -0.0002, 0.0002])
KB[:468] = out_of_eye(KB[:468].copy())
LOW = [95, 88, 178, 87, 14, 317, 402, 318, 324, 146, 91, 181, 84, 17, 314, 405, 321, 375, 77, 90, 180, 85, 16, 315, 404, 320, 307, 96, 89, 179, 86, 15, 316, 403, 319, 325]
UPP = [191, 80, 81, 82, 13, 312, 311, 310, 415, 183, 42, 41, 38, 12, 268, 271, 272, 407, 184, 74, 73, 72, 11, 302, 303, 304, 408, 185, 40, 39, 37, 0, 267, 269, 270, 409]
CORN = [78, 308, 61, 291, 76, 306, 62, 292]
LI = sorted([78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308], key=lambda i: VC[i][0])
lx = np.array([VC[i][0] for i in LI]); lz = np.array([VC[i][2] for i in LI])
def zline(x):
    z = np.interp(x, lx, lz)
    return z + 0.6 * np.maximum(0, lx[0] - x) + 0.6 * np.maximum(0, x - lx[-1])
JW = np.zeros(NV)
JW[:468] = sm((zline(VC[:468, 0]) - 0.004 * s - VC[:468, 2]) / (0.010 * s)) * (1 - 0.5 * sm((np.abs(VC[:468, 0]) - 0.03 * s) / (0.04 * s)))
JW[UPP] = 0; JW[LOW] = 1; JW[CORN] = 0.3; JW[MFAN] = 0.5
def jfield(P):
    d2 = ((P[:, None, :] - VC[None, :468]) ** 2).sum(-1); g = np.exp(-d2 / (2 * 0.015 ** 2)); return (g @ JW[:468]) / (g.sum(1) + 0.5)
rk = sorted(RING); JW[rk] = jfield(VC[rk])
HINGE = np.array([0, T[1] + 0.085 * s, T[2] - 0.015 * s]); TH = math.radians(9)
def jaw(P, wt):
    rel = P - HINGE; y2 = rel[:, 1] * math.cos(TH) - rel[:, 2] * math.sin(TH); z2 = rel[:, 1] * math.sin(TH) + rel[:, 2] * math.cos(TH)
    Pn = P.copy(); Pn[:, 1] = HINGE[1] + y2; Pn[:, 2] = HINGE[2] + z2
    return P + (Pn - P) * wt[:, None]
KM = jaw(VC, JW)
setc(KB); DB = dense(); setc(KM); DM = dense(); setc(VC); B0 = dense()
dg = bpy.context.evaluated_depsgraph_get(); ev = face.evaluated_get(dg)
dme = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
face.modifiers.clear(); face.data = dme; dme.name = "face_d"
gi = face.vertex_groups["skirt"].index
r = np.zeros(len(dme.vertices))
for v in dme.vertices:
    for g in v.groups:
        if g.group == gi: r[v.index] = g.weight
Bf = B0.copy()
for i in np.nonzero(r > 0.001)[0]:
    loc, n, _, _ = bvhw.find_nearest(Vector(B0[i])); n = np.array(n); loc = np.array(loc)
    if np.dot(n, loc - C) < 0: n = -n
    p2 = loc + n * 0.0012; sd = float(np.dot(B0[i] - loc, n)); k_ = min(1.0, r[i] * 3)
    Bf[i] = p2 if sd < 0.0012 else B0[i] * (1 - k_) + p2 * k_
skin_v = np.zeros(len(dme.vertices), bool)
for p in dme.polygons:
    if p.material_index == 0: skin_v[list(p.vertices)] = True
skin_v &= r < 0.001
Bf = out_of_eye(Bf, skin_v); KBd = out_of_eye(Bf + (DB - B0), skin_v); KMd = Bf + (DM - B0)
for v, p in zip(dme.vertices, Bf): v.co = p
face.shape_key_add(name="Basis")
for nm, K in (("blink", KBd), ("mouth_open", KMd)):
    kb = face.shape_key_add(name=nm)
    for i, p in enumerate(K): kb.data[i].co = p
    kb.value = 0.0
ca = dme.color_attributes.new("fade", 'FLOAT_COLOR', 'POINT')
fd = np.where(Bf[:, 2] < T[2] - 0.055 * s, 1 - sm((r - 0.12) / 0.45), 1 - sm((r - 0.3) / 0.7))
for i, f_ in enumerate(fd): ca.data[i].color = (f_, f_, f_, 1.0)
for p in dme.polygons: p.use_smooth = True
dme.update()
# ---- чистая кожа: по краю маски и там, где на фото поверхность видна под острым углом (текстура растянута полосами)
from PIL import ImageFilter
_nrm = np.array([v.normal[:] for v in dme.vertices]); _cd = np.array([0.03, -0.98, 0.19]); _cd /= np.linalg.norm(_cd); visf = _nrm @ _cd
uvd = np.zeros((len(dme.vertices), 2)); _ul = dme.uv_layers[0]
for lp_ in dme.loops: uvd[lp_.vertex_index] = _ul.data[lp_.index].uv
_texb = np.asarray(Image.open(S + "nw/photo_fix.jpg").convert("RGB").filter(ImageFilter.GaussianBlur(5))).astype(np.float32); _th, _tw = _texb.shape[:2]
def tex_at(idx): return _texb[np.clip(((1 - uvd[idx, 1]) * _th).astype(int), 0, _th - 1), np.clip((uvd[idx, 0] * _tw).astype(int), 0, _tw - 1)]
_BROW = [70, 63, 105, 66, 107, 55, 65, 52, 53, 46, 300, 293, 334, 296, 336, 285, 295, 282, 283, 276]
_NOSE = [1, 2, 4, 5, 6, 19, 94, 98, 97, 326, 327, 129, 358, 48, 278, 64, 294, 168, 197, 195, 45, 275, 220, 440, 115, 344, 49, 279, 102, 331]
_FEAT = sorted(set(sum([list(l) for l in eye_lps], []) + list(mouth_lp) + _BROW + _NOSE))
dF = np.min(np.sqrt(((Bf[:, None, :] - Bf[_FEAT][None]) ** 2).sum(-1)), axis=1)
allow = sm((dF - 0.007 * s) / (0.010 * s))
ck = np.maximum(sm(r / 0.30), sm((0.40 - visf) / 0.22) * allow)
_ovl = np.array([Bf[i] for i in oval]); _ovn = np.roll(_ovl, -1, axis=0)        # кайма с фото вдоль края овала (тень/контур челюсти) — тоже в чистую кожу
dO = np.full(len(Bf), 1e9)
for _a, _b in zip(_ovl, _ovn):
    _ab = _b - _a; _tt = np.clip(((Bf - _a) @ _ab) / (_ab @ _ab), 0, 1); dO = np.minimum(dO, np.linalg.norm(Bf - (_a + _tt[:, None] * _ab), axis=1))
ck = np.maximum(ck, sm(1 - dO / (0.009 * s)) * allow)
gd = np.nonzero((r < 0.001) & (visf > 0.62) & (dF > 0.012 * s))[0]; cg = tex_at(gd); lum_ = cg.mean(1); keep_ = lum_ >= np.percentile(lum_, 25); gd = gd[keep_]; cg = cg[keep_]
E0 = np.median(cg, 0); SKIN_E = E0 * 0.975
tv_ = np.nonzero(ck > 0.003)[0]; ccol = np.tile(E0, (len(dme.vertices), 1))
for a_ in range(0, len(tv_), 800):
    ii = tv_[a_:a_ + 800]; W_ = np.exp(-((Bf[ii][:, None, :] - Bf[gd][None]) ** 2).sum(-1) / (2 * 0.014 ** 2)); ws = W_.sum(1, keepdims=True)
    k_ = ws / (ws + 0.5); ccol[ii] = k_ * (W_ @ cg) / np.maximum(ws, 1e-9) + (1 - k_) * E0
ccol = ccol + (SKIN_E - ccol) * sm(r / 0.6)[:, None]
def _lin(c): c = np.asarray(c, float) / 255; return np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
_ac = dme.color_attributes.new("cc", 'FLOAT_COLOR', 'POINT'); _ak = dme.color_attributes.new("ck", 'FLOAT_COLOR', 'POINT')
for i_ in range(len(dme.vertices)):
    _ac.data[i_].color = (*_lin(ccol[i_]), 1.0); k_ = float(ck[i_]); _ak.data[i_].color = (k_, k_, k_, 1.0)
print("clean skin: verts %d of %d, skin E rgb" % ((ck > 0.5).sum(), len(ck)), SKIN_E.round(0))
# ---- голова основы: под лицом — утопить и убрать
def inside(poly, x, z):
    n = len(poly); res = np.zeros(len(x), bool); j = n - 1
    for i in range(n):
        xi, zi = poly[i]; xj, zj = poly[j]
        cnd = ((zi > z) != (zj > z)) & (x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi)
        res ^= cnd; j = i
    return res
ov = np.array([[Pf[i][0], Pf[i][2]] for i in oval]); oc_ = ov.mean(0)
front = co[:, 1] < C[1]
in0 = inside(oc_ + (ov - oc_) * 1.02, co[:, 0], co[:, 2]) & front & (co[:, 2] > 1.5)
in1 = inside(oc_ + (ov - oc_) * 0.965, co[:, 0], co[:, 2]) & front & (co[:, 2] > 1.5)
dirc = C - co; dirc /= np.linalg.norm(dirc, axis=1, keepdims=True)
co[in0] += dirc[in0] * 0.003
for v, c in zip(me.vertices, co): v.co = c
bm = bmesh.new(); bm.from_mesh(me)
dead = [f for f in bm.faces if all(in1[v.index] for v in f.verts)]
bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(me); bm.free(); me.update()
co2 = np.array([v.co[:] for v in me.vertices]); jg = body.vertex_groups.new(name="jaw"); hv2 = np.nonzero(co2[:, 2] > 1.45)[0]; jw_b = jfield(co2[hv2])
for i, w_ in zip(hv2, jw_b):
    if w_ > 0.003: jg.add([int(i)], float(w_), 'REPLACE')
# ---- материалы
img = bpy.data.images.load(S + "nw/photo_fix.jpg"); img.pack()
px = np.asarray(Image.open(S + "nw/photo.jpg").convert("RGB")).astype(np.float32)
def photo_at(i): return px[int(np.clip(lm[i, 1] * IH, 0, IH - 1)), int(np.clip(lm[i, 0] * IW, 0, IW - 1))]
skin = np.median([photo_at(i) for i in [50, 280, 205, 425, 151, 9, 199, 175, 36, 266, 101, 330, 118, 347]], 0); print("skin rgb", skin.round())
def lin(c): return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)
def emat(name, rgb, k=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*lin([c / 255 * k for c in rgb]), 1); nt.links.new(e.outputs[0], o.inputs["Surface"]); return m
def pmat(name, rgb, rough=0.6):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin([c / 255 for c in rgb]), 1); b.inputs["Roughness"].default_value = rough; return m
fm = bpy.data.materials.new("face_photo"); fm.use_nodes = True; nt = fm.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial"); mix = nt.nodes.new("ShaderNodeMixShader"); tr = nt.nodes.new("ShaderNodeBsdfTransparent")
em = nt.nodes.new("ShaderNodeEmission"); tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; tx.extension = 'EXTEND'
at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "fade"
_acc = nt.nodes.new("ShaderNodeAttribute"); _acc.attribute_name = "cc"; _ack = nt.nodes.new("ShaderNodeAttribute"); _ack.attribute_name = "ck"
_nz = nt.nodes.new("ShaderNodeTexNoise"); _nz.inputs["Scale"].default_value = 2600.0; _nz.inputs["Detail"].default_value = 3.0
_mr = nt.nodes.new("ShaderNodeMapRange"); nt.links.new(_nz.outputs["Fac"], _mr.inputs[0]); _mr.inputs[3].default_value = 0.965; _mr.inputs[4].default_value = 1.035
_mg = nt.nodes.new("ShaderNodeMix"); _mg.data_type = 'RGBA'; _mg.blend_type = 'MULTIPLY'; _mg.inputs[0].default_value = 1.0; nt.links.new(_acc.outputs["Color"], _mg.inputs[6]); nt.links.new(_mr.outputs[0], _mg.inputs[7])
_mc = nt.nodes.new("ShaderNodeMix"); _mc.data_type = 'RGBA'; nt.links.new(_ack.outputs["Fac"], _mc.inputs[0]); nt.links.new(tx.outputs["Color"], _mc.inputs[6]); nt.links.new(_mg.outputs[2], _mc.inputs[7])
nt.links.new(_mc.outputs[2], em.inputs["Color"]); nt.links.new(at.outputs["Fac"], mix.inputs[0])
nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs["Surface"])
dme.materials[0] = fm; dme.materials[1] = fm; dme.materials[2] = emat("mouth_bg", (52, 16, 18))
me.materials.clear(); me.materials.append(pmat("skin", skin, 0.55))
# ---- глазные яблоки: отдельные объекты (вращаются вокруг центра); радужка, белок и блик — с фото (nw/eye_fix.py)
EF = json.load(open(S + "nw/eye_fix.json")); _A2e = np.array([[A[0, 0], A[2, 0]], [A[0, 1], A[2, 1]]])
dimg = bpy.data.images.load(S + "nw/eye_decal.png"); dimg.alpha_mode = 'CHANNEL_PACKED'; dimg.pack()
dmt = bpy.data.materials.new("eye_decal"); dmt.use_nodes = True; nt = dmt.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial"); mix = nt.nodes.new("ShaderNodeMixShader"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); em = nt.nodes.new("ShaderNodeEmission")
tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = dimg; tx.extension = 'EXTEND'
nt.links.new(tx.outputs["Color"], em.inputs["Color"]); nt.links.new(tx.outputs["Alpha"], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs["Surface"])
for e, nm in zip(sorted(EYES, key=lambda e: e["c"][0]), ("eye_R", "eye_L")):
    ef = EF["imgL" if e["c"][0] < 0 else "imgR"]; c = e["c"]; rirm = ef["r_m"] * s
    eimg = bpy.data.images.load(S + "nw/eye_tex_%s.png" % ("imgL" if c[0] < 0 else "imgR")); eimg.pack()
    emt = bpy.data.materials.new(nm); emt.use_nodes = True; nt = emt.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); mix = nt.nodes.new("ShaderNodeMixShader"); em = nt.nodes.new("ShaderNodeEmission"); gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = eimg; tx.extension = 'EXTEND'; fr = nt.nodes.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.38
    gl.inputs["Roughness"].default_value = 0.04; em.inputs["Strength"].default_value = 1.0
    nt.links.new(tx.outputs["Color"], em.inputs["Color"]); nt.links.new(fr.outputs[0], mix.inputs[0]); nt.links.new(em.outputs[0], mix.inputs[1]); nt.links.new(gl.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs["Surface"])
    # взгляд как на фото: центр радужки — в уточнённой точке фото
    uv0 = np.array([ef["c"][0] / IW, ef["c"][1] / IH]); yv = (c[1] - R_EYE - T[1]) / s
    gx, gz = ef["g"][0] * s, ef["g"][1] * s; print("eye centre check mm", ((np.array(ef["ce"]) * s + T - c) * 1e3).round(3))
    gdir = Vector((gx, -math.sqrt(R_EYE ** 2 - gx * gx - gz * gz), gz)).normalized(); Rg = Vector((0, -1, 0)).rotation_difference(gdir).to_matrix()
    print(nm, "iris r mm %.2f (was %.2f), gaze offset mm %.2f %.2f" % (rirm * 1e3, e["rir"] * 1e3, gx * 1e3, gz * 1e3))
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=R_EYE)
    uvl = bm.loops.layers.uv.verify(); Rt = 2.0 * rirm
    for f in bm.faces:
        f.smooth = True
        for l in f.loops:
            v = l.vert.co; l[uvl].uv = (0.5 + v.x / (2 * Rt), 0.5 + v.z / (2 * Rt)) if v.y < 0 else (0.01, 0.01)
    for v in bm.verts: v.co = Rg @ v.co
    m = bpy.data.meshes.new(nm); bm.to_mesh(m); bm.free(); m.materials.append(emt)
    o = bpy.data.objects.new(nm, m); bpy.context.scene.collection.objects.link(o); o.location = c
    # накладка перед глазным яблоком: фото с прозрачностью (полоса ресниц и подводки, край век, уголки) — как на фото
    Pl = np.array([VC[i] for i in e["lp"]]) - c; ph_ = np.arctan2(Pl[:, 0], -Pl[:, 1]); ps_ = np.arcsin(np.clip(Pl[:, 2] / np.linalg.norm(Pl, axis=1), -1, 1))
    Rd = R_EYE + 0.00025; NPH, NPS = 56, 36
    phs = np.linspace(max(ph_.min() - 0.22, -1.35), min(ph_.max() + 0.22, 1.35), NPH); pss = np.linspace(ps_.min() - 0.22, ps_.max() + 0.25, NPS)
    dv_ = []; duv = []
    for b_ in pss:
        for a_ in phs:
            q = c + Rd * np.array([math.sin(a_) * math.cos(b_), -math.cos(a_) * math.cos(b_), math.sin(b_)]); dv_.append(q)
            w_ = np.r_[(q - T) / s, 1.0] @ A; duv.append((w_[0], 1 - w_[1]))
    dfc = [(r_ * NPH + k_, r_ * NPH + k_ + 1, (r_ + 1) * NPH + k_ + 1, (r_ + 1) * NPH + k_) for r_ in range(NPS - 1) for k_ in range(NPH - 1)]
    dm_ = bpy.data.meshes.new("decal_" + nm[-1]); dm_.from_pydata([tuple(q) for q in dv_], [], dfc); dm_.update()
    ul_ = dm_.uv_layers.new(name="UVMap")
    for lp_ in dm_.loops: ul_.data[lp_.index].uv = duv[lp_.vertex_index]
    for p_ in dm_.polygons: p_.use_smooth = True
    dm_.materials.append(dmt)
    do = bpy.data.objects.new("decal_" + nm[-1], dm_); bpy.context.scene.collection.objects.link(do)
    do.shape_key_add(name="Basis"); kb_ = do.shape_key_add(name="blink"); beta = 1.05 * float(ps_.max() - ps_.min())
    for i_, q in enumerate(dv_):
        rl = q - c; kb_.data[i_].co = c + np.array([rl[0], rl[1] * math.cos(beta) - rl[2] * math.sin(beta), rl[1] * math.sin(beta) + rl[2] * math.cos(beta)])
    kb_.value = 0.0
# ---- зубы: верхний ряд неподвижен, нижний — с ключом «mouth_open»
tv = []; tf = []; tw = []
def tooth_row(widths, z_top, z_bot, y0, wj):
    xs = [0.0]
    for w_ in widths: xs.append(xs[-1] + w_)
    for sgn in (1, -1):
        for a, b in zip(xs, xs[1:]):
            base = len(tv)
            for iz, z in enumerate((z_top, (z_top + z_bot) / 2, z_bot)):
                for ix, fx in enumerate((0.04, 0.5, 0.96)):
                    x = sgn * (a + (b - a) * fx) ; y = y0 + 14.0 * x * x + (-0.0004 if ix == 1 else 0) + (0.0003 if iz == 2 else 0)
                    tv.append((mcen[0] + x, y, z)); tw.append(wj)
            for iz in range(2):
                for ix in range(2):
                    q = [base + iz * 3 + ix, base + iz * 3 + ix + 1, base + iz * 3 + ix + 4, base + iz * 3 + ix + 3]
                    tf.append(q if sgn > 0 else q[::-1])
zm = mcen[2]; yl = mcen[1] + 0.0045 * s
tooth_row([w_ * s for w_ in (0.0084, 0.0066, 0.0074, 0.0068, 0.0066)], zm + 0.0085 * s, zm - 0.0012 * s, yl, 0.0)
tooth_row([w_ * s for w_ in (0.0054, 0.0058, 0.0066, 0.0066, 0.0066)], zm - 0.0030 * s, zm - 0.0115 * s, yl + 0.0018 * s, 1.0)
tme = bpy.data.meshes.new("teeth"); tme.from_pydata(tv, [], tf); tme.update()
for p in tme.polygons: p.use_smooth = True
tme.materials.append(emat("tooth", (236, 230, 220), 0.86))
teeth = bpy.data.objects.new("teeth", tme); bpy.context.scene.collection.objects.link(teeth)
teeth.shape_key_add(name="Basis"); kb = teeth.shape_key_add(name="mouth_open")
TK = jaw(np.array(tv), np.array(tw))
for i, p in enumerate(TK): kb.data[i].co = p
kb.value = 0.0
# ================= брови, ресницы, стрелки: отдельные волоски
bvhf = BVHTree.FromPolygons(Bf.tolist(), [p.vertices[:] for p in dme.polygons])
def surf(p):
    loc, n, _, _ = bvhf.find_nearest(Vector(p)); n = np.array(n); loc = np.array(loc)
    if n[1] > 0: n = -n
    return loc, n
rp = np.array([r[list(p.vertices)].mean() for p in dme.polygons]); co3 = np.array([v.co[:] for v in me.vertices]); nfix = 0
for i in np.nonzero(co3[:, 2] > 1.55)[0]:
    hit = bvhf.find_nearest(Vector(co3[i]), 0.008)
    if hit[0] is None or rp[hit[2]] > 0.45: continue
    n = np.array(hit[1]); loc = np.array(hit[0])
    if np.dot(n, loc - C) < 0: n = -n
    sd = float(np.dot(co3[i] - loc, n))
    if sd > -0.0025: me.vertices[i].co = Vector(co3[i] - n * (sd + 0.0025)); nfix += 1
me.update(); print("base verts tucked under face:", nfix)
def curve_obj(name, strands, mat):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.0; cu.bevel_resolution = 1; cu.use_fill_caps = True
    for pts, rads in strands:
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for k, (p, rd) in enumerate(zip(pts, rads)): sp.points[k].co = (*p, 1.0); sp.points[k].radius = rd
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o); cu.materials.append(mat); return o
def to_mesh(o):
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    m = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); nm = o.name; cu = o.data
    bpy.data.objects.remove(o); bpy.data.curves.remove(cu)
    for p in m.polygons: p.use_smooth = True
    o2 = bpy.data.objects.new(nm, m); bpy.context.scene.collection.objects.link(o2); return o2
# край век на плотной сетке: рёбра между кожей и «фоном глаза»
me_edges = {}
for p in dme.polygons:
    vs = list(p.vertices)
    for a, b in zip(vs, vs[1:] + vs[:1]): me_edges.setdefault((min(a, b), max(a, b)), set()).add(p.material_index)
lid_loops = trace([e for e, ms in me_edges.items() if ms == {0, 1}]); print("lid loops", [len(l) for l in lid_loops[:3]])
rng = np.random.default_rng(3); UPV = np.array([0, 0, 1.0]); FW = np.array([0, -1.0, 0])
def pl(P, t):
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; L /= L[-1]
    return np.array([np.interp(t, L, P[:, k]) for k in range(3)])
_bp = []
for e in EYES:
    for i in e["lp"]:
        if Pf[i][2] > e["c"][2] + 0.25 * e["rir"]: _bp.append(px[int(np.clip(lm[i, 1] * IH, 0, IH - 1)), int(np.clip(lm[i, 0] * IW, 0, IW - 1))])
LASHC = np.percentile(np.array(_bp), 35, axis=0) * 0.93; print("lash band rgb", LASHC.round())
LASH = []                                   # параметры волосков (одни и те же для открытого и закрытого века)
for lp in lid_loops[:2]:
    lp = list(lp); X = Bf[lp, 0]; i0 = int(np.argmin(X)); lp = lp[i0:] + lp[:i0]; i1 = int(np.argmax(Bf[lp, 0]))
    ch1 = lp[:i1 + 1]; ch2 = lp[i1:] + [lp[0]]
    up, lo = (ch1, ch2[::-1]) if Bf[ch1, 2].mean() > Bf[ch2, 2].mean() else (ch2[::-1], ch1)
    if abs(Bf[up[0], 0]) < abs(Bf[up[-1], 0]): up = up[::-1]; lo = lo[::-1]          # от наружного угла к внутреннему
    lat = np.array([np.sign(Bf[up[0], 0] - Bf[up[-1], 0]), 0, 0])
    par = [(True, 0.02 + 0.88 * (j + rng.random()) / 260, rng.normal(), rng.normal(), rng.normal()) for j in range(260)]
    par += [(False, 0.07 + 0.75 * (j + rng.random()) / 50, rng.normal(), rng.normal(), rng.normal()) for j in range(50)]
    cb = Bf[up[0]]; best = None
    for dz0 in np.linspace(-0.003, 0.002, 6) * s:
        for al_ in np.radians(np.linspace(-35, 45, 17)):
            dv = lat * math.cos(al_) + UPV * math.sin(al_); lum = []
            for d_ in np.linspace(0.002, 0.009, 8) * s:
                loc, _ = surf(cb + UPV * dz0 + dv * d_ + FW * 0.004); uv = np.r_[(loc - T) / s, 1.0] @ A
                lum.append(px[int(np.clip(uv[1] * IH, 0, IH - 1)), int(np.clip(uv[0] * IW, 0, IW - 1))].mean())
            if best is None or np.mean(lum) < best[0]: best = (float(np.mean(lum)), dz0, dv)
    print("wing: lum %.0f, dz %.1f mm, angle %.0f deg" % (best[0], best[1] * 1e3, math.degrees(math.asin(best[2][2]))))
    LASH.append((up, lo, lat, par, best[1], best[2]))
def lashes(Pd, closed):
    out = []; liner = []
    for up, lo, lat, par, wdz, dw in LASH:
        PU = Pd[up]; PL = Pd[lo]
        for upper, t, n1, n2, n3 in par:
            root = pl(PU if upper else PL, t) + FW * 0.0002 + UPV * 0.00025 * n3
            cat = math.exp(-((t - 0.16) / 0.30) ** 2)                               # к наружному углу — длиннее и в сторону виска («стрелка»)
            L = ((0.0046 + 0.0014 * cat) if upper else (0.0034 + 0.0010 * cat)) * s * (1 + 0.08 * n1)
            if upper: L *= 0.55 + 0.45 * float(sm(t / 0.16))                     # у самого наружного уголка — короче (без «веера»)
            phi = math.radians((40 - 52 * t) + 4 * n2)
            d0 = FW * math.cos(phi) + lat * math.sin(phi)
            if upper and not closed: P1 = root + d0 * 0.50 * L - UPV * 0.10 * L; P2 = root + d0 * 0.80 * L + UPV * (0.36 + 0.14 * cat) * L
            elif upper:              P1 = root + d0 * 0.50 * L - UPV * 0.24 * L; P2 = root + d0 * 0.86 * L - UPV * 0.22 * L
            else:                    P1 = root + d0 * 0.45 * L - UPV * 0.14 * L; P2 = root + d0 * 0.66 * L - UPV * 0.46 * L
            us = np.linspace(0, 1, 7); r0 = (0.000035 if upper else 0.000028) * s
            out.append(([(1 - u) ** 2 * root + 2 * u * (1 - u) * P1 + u * u * P2 for u in us], [r0 * (1 - 0.8 * u ** 1.5) for u in us]))
        # стрелка: объёмная линия по краю верхнего века с хвостиком за наружный угол
        ts = np.linspace(0.78, 0.0, 14); pts = [pl(PU, t) + FW * 0.00025 + UPV * 0.00035 for t in ts]
        rads = [(0.00020 + 0.00062 * (1 - t / 0.78) ** 1.3) * s for t in ts]
        corner = pl(Pd[up], 0.0); cb = pl(Bf[up], 0.0); LW = 0.0105 * s
        for k in range(1, 8):
            f_ = k / 7; loc, nrm = surf(cb + UPV * wdz * min(1, f_ * 2.5) + dw * LW * f_ + FW * 0.004)
            pts.append(loc + nrm * 0.0002 + (corner - cb) * (1 - f_) ** 2); rads.append(0.00085 * s * (1 - f_) ** 0.9 + 0.00004)
        liner.append((pts, rads))
    return out, liner
lash_m = emat("lash", LASHC)
objs = {}
for closed in (False, True):
    st, ln = lashes(KBd if closed else Bf, closed)
    objs[closed] = to_mesh(curve_obj("lashes" if not closed else "lashes_c", st, lash_m))
lo_ = objs[False]; lo_.shape_key_add(name="Basis"); kb = lo_.shape_key_add(name="blink")
for i, v in enumerate(objs[True].data.vertices): kb.data[i].co = v.co
kb.value = 0.0
m_ = objs[True].data; bpy.data.objects.remove(objs[True]); bpy.data.meshes.remove(m_)
def chain(ids, t): return pl(np.array([Pf[i] for i in ids]), t)
BROWS = [([107, 66, 105, 63, 70], [55, 65, 52, 53, 46]), ([336, 296, 334, 293, 300], [285, 295, 282, 283, 276])]
bcol = np.percentile([photo_at(i) for b in BROWS for c_ in b for i in c_], 30, axis=0) * 1.0; print("brow rgb", bcol.round())
brow = []
_A2 = np.array([[A[0, 0], A[2, 0]], [A[0, 1], A[2, 1]]])
def px3d(q):
    """точка фото (пиксели) -> точка на поверхности лица"""
    uv = np.array([q[0] / IW, q[1] / IH]); y = (Pf[9][1] - T[1]) / s
    for _ in range(5):
        x, z = np.linalg.solve(_A2, uv - A[3] - A[1] * y)
        p = s * np.array([x, y, z]) + T
        loc = bvhf.ray_cast(Vector((p[0], p[1] - 0.2, p[2])), Vector((0, 1, 0)))[0]
        if loc is None: break
        y = (loc[1] - T[1]) / s
    return s * np.array([x, y, z]) + T
BPX = json.load(open(S + "nw/brow_px.json"))
BR3 = [(np.array([px3d(q) for q in BPX[k]["up"]]), np.array([px3d(q) for q in BPX[k]["lo"]])) for k in ("imgL", "imgR")]
def _w3(P_): return _brow_warp((np.array(P_) - T) / s) * s + T
BR3 = [(_w3((u_ + l_) / 2 + (u_ - l_) * 0.80), _w3((u_ + l_) / 2 - (u_ - l_) * 0.80)) for u_, l_ in BR3]
for k_, (u3, l3) in zip(("imgL", "imgR"), BR3): print("brow3d", k_, "inner", ((u3[0] + l3[0]) / 2).round(4), "outer", ((u3[-1] + l3[-1]) / 2).round(4))
for up_ids, lo_ids in BR3:
    chain = lambda P_, t_: pl(P_, t_)
    for j in range(460):
        u = 0.04 + 0.9 * rng.random(); v = float(np.clip(0.5 + 0.33 * rng.normal(), 0.02, 0.98))
        a = chain(lo_ids, u); b = chain(up_ids, u); pos = a + (b - a) * v
        al = (chain(lo_ids, min(1, u + 0.05)) + chain(up_ids, min(1, u + 0.05))) / 2 - (chain(lo_ids, max(0, u - 0.05)) + chain(up_ids, max(0, u - 0.05))) / 2
        al /= np.linalg.norm(al); ac = b - a; ac -= al * np.dot(ac, al); ac /= np.linalg.norm(ac)
        bh = float(sm(u / 0.3)); beta = math.radians((1 - bh) * 68 + bh * 30 * (1 - 2 * v) + 6 * rng.normal())
        d = al * math.cos(beta) + ac * math.sin(beta)
        L = (0.0052 - 0.0014 * u) * s * (1 + 0.15 * rng.normal())
        pts = []; taus = np.linspace(0, 1, 6)
        for tau in taus:
            loc, nrm = surf(pos + d * L * tau)
            pts.append(loc + nrm * (0.00015 + 0.0010 * math.sin(math.pi * tau * 0.8) * (0.6 + 0.4 * rng.random())))
        r0 = 0.000045 * s
        brow.append((pts, [r0 * (1 - 0.75 * tau ** 1.5) for tau in taus]))
to_mesh(curve_obj("brows", brow, pmat("brow", bcol, 0.5)))
json.dump({"hinge": HINGE.tolist(), "th": TH, "s": s, "T": T.tolist(), "C": C.tolist(), "skin": skin.tolist(), "skinE": SKIN_E.tolist(), "eyes": [e["c"].tolist() for e in EYES]}, open(S + "nw/head2.json", "w"))
PRE = 0.08
for on in ("face", "lashes", "decal_L", "decal_R"):
    o_ = bpy.data.objects.get(on)
    if not o_ or not o_.data.shape_keys or "blink" not in o_.data.shape_keys.key_blocks: print("no blink key:", on); continue
    kbs = o_.data.shape_keys.key_blocks; n_ = len(o_.data.vertices)
    b0 = np.zeros(n_ * 3); kbs["Basis"].data.foreach_get("co", b0); k1 = np.zeros(n_ * 3); kbs["blink"].data.foreach_get("co", k1)
    dlt_ = PRE * (k1 - b0)
    for kb_ in kbs:
        if kb_.name == "blink": continue
        a_ = np.zeros(n_ * 3); kb_.data.foreach_get("co", a_); kb_.data.foreach_set("co", a_ + dlt_)
    o_.data.vertices.foreach_set("co", b0 + dlt_); o_.data.update()
    print("pre-blink", on, "max shift mm %.2f" % (np.abs(dlt_).max() * 1e3))
bpy.ops.wm.save_as_mainfile(filepath=S + "nw/head3.blend"); print("saved head3")
