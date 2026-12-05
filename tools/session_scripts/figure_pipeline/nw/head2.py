"""Голова фигуры: лицо с фото (сетка + текстура) на голове основы тела; форма головы подгоняется под лицо.
Объёмные брови и ресницы — отдельными волосками (кривые)."""
import bpy, bmesh, json, math, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
D = json.load(open(S + "nw/lm.json")); lm = np.array(D["lm"]); IW, IH = D["w"], D["h"]
V0 = np.load(S + "nw/face_V478.npy")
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
Q = []; Dv = []
for i in range(468):
    q, _ = radial(bvh0, Pf[i])
    if q is not None and np.linalg.norm(Pf[i] - q) < 0.02: Q.append(q); Dv.append(Pf[i] - q)
Q = np.array(Q); Dv = np.array(Dv); nd = np.linalg.norm(Dv, axis=1)
print("fit offsets mm: mean %.1f, p90 %.1f, max %.1f" % (nd.mean() * 1e3, np.percentile(nd, 90) * 1e3, nd.max() * 1e3))
hv = np.nonzero(co[:, 2] > 1.45)[0]
SIG = 0.020; d2 = ((co[hv][:, None, :] - Q[None]) ** 2).sum(-1); Wt = np.exp(-d2 / (2 * SIG * SIG))
co[hv] += (Wt @ Dv) / (Wt.sum(1, keepdims=True) + 2.0)
bvhw = BVHTree.FromPolygons(co.tolist(), polys)
# ---- сетка лица: 468 точек + заполнение глаз + «юбка» по голове (текстура фото продолжается на лоб, скулы и под подбородок)
T3 = [t for t in tris if max(t) < 468]
ecount = {}
for t in T3:
    for a, b in ((t[0], t[1]), (t[1], t[2]), (t[0], t[2])): ecount[(min(a, b), max(a, b))] = ecount.get((min(a, b), max(a, b)), 0) + 1
bed = [e for e, c in ecount.items() if c == 1]
adj = {}
for a, b in bed: adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
loops = []; seen = set()
for st in adj:
    if st in seen: continue
    lp = [st]; seen.add(st); cur = st
    while True:
        nx = [n for n in adj[cur] if n not in seen]
        if not nx: break
        cur = nx[0]; lp.append(cur); seen.add(cur)
    loops.append(lp)
loops.sort(key=len, reverse=True); print("boundary loops", [len(l) for l in loops])
oval = loops[0]
verts = [Pf[i].copy() for i in range(468)]; uvs = [(lm[i, 0], 1 - lm[i, 1]) for i in range(468)]; rr = [0.0] * 468
faces = [tuple(t) for t in T3]
for lp in loops[1:]:
    cen = np.mean([Pf[i] for i in lp], 0)
    ic = min((468, 473), key=lambda k: np.linalg.norm(Pf[k] - cen))
    if len(lp) == 16: c = Pf[ic].copy(); c[1] = cen[1] - 0.0012 * s; cuv = (lm[ic, 0], 1 - lm[ic, 1])
    else: c = cen.copy(); cuv = (float(np.mean([lm[i, 0] for i in lp])), 1 - float(np.mean([lm[i, 1] for i in lp])))
    ci = len(verts); verts.append(c); uvs.append(cuv); rr.append(0.0)
    for a, b in zip(lp, lp[1:] + lp[:1]): faces.append((a, b, ci))
A, *_ = np.linalg.lstsq(np.c_[V0[:468], np.ones(468)], lm[:468, :2], rcond=None)
res = np.c_[V0[:468], np.ones(468)] @ A - lm[:468, :2]; print("affine fit rms px %.1f" % (np.sqrt((res ** 2).sum(1).mean()) * IW))
cen = np.mean([Pf[i] for i in oval], 0)
ring_prev = list(oval); NR = 3
for k in range(1, NR + 1):
    ring = []
    for i in oval:
        o = Pf[i] - cen; o[1] = 0; o /= np.linalg.norm(o)
        g = Pf[i] + o * 0.012 * s * k
        q, n = radial(bvhw, g)
        if q is None: q = g; n = (g - C) / np.linalg.norm(g - C)
        if np.dot(n, q - C) < 0: n = -n
        p = q + n * 0.0008
        loc = (p - T) / s
        uv = np.r_[loc, 1.0] @ A
        ring.append(len(verts)); verts.append(p); uvs.append((uv[0], 1 - uv[1])); rr.append(k / NR)
    n_ = len(oval)
    for j in range(n_):
        a, b = ring_prev[j], ring_prev[(j + 1) % n_]; c_, d_ = ring[(j + 1) % n_], ring[j]
        faces.append((a, b, c_)); faces.append((a, c_, d_))
    ring_prev = ring
bm = bmesh.new(); bv = [bm.verts.new(v) for v in verts]
for f in faces:
    try: bm.faces.new([bv[i] for i in f])
    except ValueError: pass
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
bm.verts.ensure_lookup_table(); bm.normal_update()
if bm.verts[1].normal.y > 0:
    for f in bm.faces: f.normal_flip()
uvl = bm.loops.layers.uv.verify(); dl = bm.verts.layers.deform.verify()
for f in bm.faces:
    f.smooth = True
    for l in f.loops: l[uvl].uv = uvs[l.vert.index]
for v in bm.verts: v[dl][0] = rr[v.index]
fme = bpy.data.meshes.new("face"); bm.to_mesh(fme); bm.free()
face = bpy.data.objects.new("face", fme); bpy.context.scene.collection.objects.link(face); face.vertex_groups.new(name="skirt")
sub = face.modifiers.new("sub", "SUBSURF"); sub.levels = 2; sub.render_levels = 2
dg = bpy.context.evaluated_depsgraph_get(); ev = face.evaluated_get(dg)
dme = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
face.modifiers.clear(); face.data = dme; dme.name = "face_d"
gi = face.vertex_groups["skirt"].index
r = np.zeros(len(dme.vertices))
for v in dme.vertices:
    for g in v.groups:
        if g.group == gi: r[v.index] = g.weight
for v in dme.vertices:                      # юбка — точно по поверхности головы
    if r[v.index] > 0.001:
        loc, n, _, _ = bvhw.find_nearest(v.co)
        n = np.array(n); loc = np.array(loc)
        if np.dot(n, loc - C) < 0: n = -n
        p2 = Vector(loc + n * 0.0012); sd = float(np.dot(np.array(v.co) - loc, n))
        v.co = p2 if sd < 0.0012 else v.co.lerp(p2, min(1.0, r[v.index] * 3))
ca = dme.color_attributes.new("fade", 'FLOAT_COLOR', 'POINT')
fd = 1 - sm((r - 0.3) / 0.7)
for i, f_ in enumerate(fd): ca.data[i].color = (f_, f_, f_, 1.0)
for p in dme.polygons: p.use_smooth = True
# ---- голова основы: под лицом — утопить и убрать
def inside(poly, x, z):
    n = len(poly); res = np.zeros(len(x), bool); j = n - 1
    for i in range(n):
        xi, zi = poly[i]; xj, zj = poly[j]
        cnd = ((zi > z) != (zj > z)) & (x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi)
        res ^= cnd; j = i
    return res
ov = np.array([[Pf[i][0], Pf[i][2]] for i in oval]); oc = ov.mean(0)
front = co[:, 1] < C[1]
in0 = inside(oc + (ov - oc) * 1.02, co[:, 0], co[:, 2]) & front & (co[:, 2] > 1.5)
in1 = inside(oc + (ov - oc) * 0.965, co[:, 0], co[:, 2]) & front & (co[:, 2] > 1.5)
dirc = C - co; dirc /= np.linalg.norm(dirc, axis=1, keepdims=True)
co[in0] += dirc[in0] * 0.003
for v, c in zip(me.vertices, co): v.co = c
bm = bmesh.new(); bm.from_mesh(me)
dead = [f for f in bm.faces if all(in1[v.index] for v in f.verts)]
bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(me); bm.free(); me.update()
print("removed base faces under photo face:", len(dead))
# ---- материалы
img = bpy.data.images.load(S + "nw/photo.jpg"); img.pack()
px = np.asarray(Image.open(S + "nw/photo.jpg").convert("RGB")).astype(np.float32)
def photo_at(i): return px[int(np.clip(lm[i, 1] * IH, 0, IH - 1)), int(np.clip(lm[i, 0] * IW, 0, IW - 1))]
skin_ids = [50, 280, 205, 425, 151, 9, 199, 175, 36, 266, 101, 330, 118, 347]
skin = np.median([photo_at(i) for i in skin_ids], 0); print("skin rgb", skin.round())
def lin(c): return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)
fm = bpy.data.materials.new("face_photo"); fm.use_nodes = True; nt = fm.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial"); mix = nt.nodes.new("ShaderNodeMixShader"); tr = nt.nodes.new("ShaderNodeBsdfTransparent")
em = nt.nodes.new("ShaderNodeEmission"); tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; tx.extension = 'EXTEND'
at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "fade"
nt.links.new(tx.outputs["Color"], em.inputs["Color"]); nt.links.new(at.outputs["Fac"], mix.inputs[0])
nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs["Surface"])
dme.materials.clear(); dme.materials.append(fm)
def pmat(name, rgb, rough=0.6):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin([c / 255 for c in rgb]), 1); b.inputs["Roughness"].default_value = rough; return m
me.materials.clear(); me.materials.append(pmat("skin", skin, 0.55))
# ---- брови и ресницы: отдельные волоски
bvhf = BVHTree.FromPolygons([v.co[:] for v in dme.vertices], [p.vertices[:] for p in dme.polygons])
def surf(p):
    loc, n, _, _ = bvhf.find_nearest(Vector(p)); n = np.array(n); loc = np.array(loc)
    if n[1] > 0: n = -n
    return loc, n
def chain(ids, t):
    P = np.array([Pf[i] for i in ids]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; L /= L[-1]
    return np.array([np.interp(t, L, P[:, k]) for k in range(3)])
def curves(name, strands, mat):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.0; cu.bevel_resolution = 1; cu.use_fill_caps = True
    for pts, rads in strands:
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for k, (p, rd) in enumerate(zip(pts, rads)): sp.points[k].co = (*p, 1.0); sp.points[k].radius = rd
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o); cu.materials.append(mat); return o
rng = np.random.default_rng(3)
UPV = np.array([0, 0, 1.0]); FW = np.array([0, -1.0, 0])
EYES = [([33, 246, 161, 160, 159, 158, 157, 173, 133], [33, 7, 163, 144, 145, 153, 154, 155, 133]),
        ([263, 466, 388, 387, 386, 385, 384, 398, 362], [263, 249, 390, 373, 374, 380, 381, 382, 362])]
lash = []
for up_ids, lo_ids in EYES:
    lat = np.array([np.sign(Pf[up_ids[0]][0] - Pf[up_ids[-1]][0]), 0, 0])        # к виску
    for ids, upper, n_ in ((up_ids, True, 90), (lo_ids, False, 50)):
        for j in range(n_):
            t = (0.03 + 0.87 * (j + rng.random()) / n_) if upper else (0.08 + 0.74 * (j + rng.random()) / n_)
            root, nrm = surf(chain(ids, t))
            root = root + nrm * 0.0002 + UPV * (0.0003 * rng.normal() )
            prof = math.sin(math.pi * min(1.0, (1 - t) * 0.95 + 0.12)) ** 0.6       # длиннее к наружной трети
            L = ((0.0058 + 0.0028 * prof) if upper else (0.0036 + 0.0016 * prof)) * s * (1 + 0.10 * rng.normal())
            phi = math.radians((34 - 46 * t) + 5 * rng.normal())
            d0 = FW * math.cos(phi) + lat * math.sin(phi)
            if upper: P1 = root + d0 * 0.50 * L - UPV * 0.10 * L; P2 = root + d0 * 0.80 * L + UPV * 0.44 * L
            else:     P1 = root + d0 * 0.45 * L - UPV * 0.14 * L; P2 = root + d0 * 0.66 * L - UPV * 0.46 * L
            us = np.linspace(0, 1, 7)
            pts = [(1 - u) ** 2 * root + 2 * u * (1 - u) * P1 + u * u * P2 for u in us]
            r0 = (0.000065 if upper else 0.00005) * s
            lash.append((pts, [r0 * (1 - 0.8 * u ** 1.5) for u in us]))
lash_m = pmat("lash", (16, 12, 10), 0.35)
curves("lashes", lash, lash_m)
BROWS = [([107, 66, 105, 63, 70], [55, 65, 52, 53, 46]), ([336, 296, 334, 293, 300], [285, 295, 282, 283, 276])]   # от переносицы к виску
bcol = np.percentile([photo_at(i) for b in BROWS for c_ in b for i in c_], 30, axis=0) * 0.85; print("brow rgb", bcol.round())
brow = []
for up_ids, lo_ids in BROWS:
    for j in range(380):
        u = 0.04 + 0.9 * rng.random(); v = float(np.clip(0.5 + 0.24 * rng.normal(), 0.04, 0.96))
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
curves("brows", brow, pmat("brow", bcol, 0.5))
json.dump({"s": s, "T": T.tolist(), "C": C.tolist(), "skin": skin.tolist()}, open(S + "nw/head2.json", "w"))
bpy.ops.wm.save_as_mainfile(filepath=S + "nw/head2.blend"); print("saved head2")
