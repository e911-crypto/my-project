"""Причёска по фото: волнистое каре до плеч, прямой пробор, платиновый блонд. На входе — .blend с Hair_long01."""
import bpy, bmesh, sys, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
src, out = sys.argv[sys.argv.index("--")+1:][:2]
bpy.ops.wm.open_mainfile(filepath=S + src)
hair = bpy.data.objects["Hair_long01"]; me = hair.data; face = bpy.data.objects["face"]
Z0, Z_END, Z_SRC_END = 0.0, -0.245, -0.719        # ниже Z0 длина сжимается: концы на уровне плеч
ZW = 0.035                                        # выше — прямые волосы, ниже — волны
LAM = 0.082; AMAX = 0.011; CY = 0.03
def sm(a): a = np.clip(a, 0, 1); return a * a * (3 - 2 * a)
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
bm.to_mesh(me); bm.free(); me.update()
mw = hair.matrix_world; mi = mw.inverted()
P = np.array([(mw @ v.co)[:] for v in me.vertices])
z = P[:, 2].copy()
# длина: пряди слегка вытягиваются (передние доходят до плеч), всё, что ниже плеч, срезается (край кончиков — в альфе текстуры)
z = np.where(z < Z0, Z0 + (z - Z0) * 1.75, z)
def wave_terms(x, y, zz):
    t = np.clip((ZW - zz) / (ZW - Z_END), 0, 1)
    th = np.arctan2(x, -(y - CY))
    ph = 2 * np.pi * zz / LAM + 1.2 * np.cos(th)
    A = AMAX * sm(t / 0.35)
    return t, ph, A
t, ph, A = wave_terms(P[:, 0], P[:, 1], z)
d = 0.006 * t + A * (0.5 + 0.5 * np.sin(ph)) * 2 - A * 0.4 + 0.010 * sm((t - 0.8) / 0.2)
r = np.stack([P[:, 0], P[:, 1] - CY], 1); rn = np.linalg.norm(r, axis=1, keepdims=True); rd = r / np.maximum(rn, 1e-6)
Q = P.copy(); Q[:, 2] = z; Q[:, 0] += rd[:, 0] * d; Q[:, 1] += rd[:, 1] * d
# затылок: волосы ближе к шее (у бюста нет спины и плеч)
bk = 0.5 * sm((-0.04 - Q[:, 2]) / 0.14) * (Q[:, 1] > 0.05)
Q[:, 1] = 0.05 + (Q[:, 1] - 0.05) * (1 - bk)
# ---- пряди у лица: завести на края лица (как на фото) и уложить поверх поверхности лица
dg = bpy.context.evaluated_depsgraph_get()
bvhs = [BVHTree.FromObject(bpy.data.objects[n], dg) for n in ("face", "skull") if n in bpy.data.objects]
ax = np.abs(Q[:, 0])
INz = 0.014 + 0.012 * sm((0.0 - Q[:, 2]) / 0.06)                       # ниже глаз пряди заходят на щёки сильнее
wf = sm((-Q[:, 1] - 0.0) / 0.03) * sm((0.075 - Q[:, 2]) / 0.03) * sm((Q[:, 2] + 0.17) / 0.04) * sm((ax - 0.03) / 0.03)
Q[:, 0] -= np.sign(Q[:, 0]) * INz * wf
moved = 0
for i in np.nonzero(wf > 0.02)[0]:
    ys = []
    for bv in bvhs:
        hit = bv.ray_cast(Vector((Q[i, 0], -0.5, Q[i, 2])), Vector((0, 1, 0)))
        if hit[0] is not None: ys.append(hit[0].y)
    if ys and Q[i, 1] > min(ys) - 0.004:
        Q[i, 1] = min(ys) - 0.004; moved += 1
print("draped on face:", moved)
for v, q in zip(me.vertices, Q): v.co = mi @ Vector(q)
me.update()
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
dead = [f for f in bm.faces if np.mean([Q[v.index, 2] for v in f.verts]) < Z_END - 0.022]
bmesh.ops.delete(bm, geom=dead, context='FACES')
bm.to_mesh(me); bm.free(); me.update()
Q = np.array([(mw @ v.co)[:] for v in me.vertices])

# ---- текстура: платиновый блонд + светотень волн (запекается по развёртке)
TS = 1024
Xb = np.zeros((TS, TS), np.float32); Yb = Xb.copy(); Zb = Xb.copy() + 9.0; Cb = np.zeros((TS, TS), bool)
uv = me.uv_layers.active.data
me.calc_loop_triangles()
for tri in me.loop_triangles:
    p = Q[list(tri.vertices)]
    q = np.array([[uv[l].uv[0] * (TS - 1), (1 - uv[l].uv[1]) * (TS - 1)] for l in tri.loops])
    x0, x1 = int(np.floor(q[:, 0].min())), int(np.ceil(q[:, 0].max())); y0, y1 = int(np.floor(q[:, 1].min())), int(np.ceil(q[:, 1].max()))
    xs, ys = np.meshgrid(np.arange(max(x0, 0), min(x1, TS - 1) + 1), np.arange(max(y0, 0), min(y1, TS - 1) + 1))
    den = (q[1, 1] - q[2, 1]) * (q[0, 0] - q[2, 0]) + (q[2, 0] - q[1, 0]) * (q[0, 1] - q[2, 1])
    if abs(den) < 1e-9: continue
    a = ((q[1, 1] - q[2, 1]) * (xs - q[2, 0]) + (q[2, 0] - q[1, 0]) * (ys - q[2, 1])) / den
    b = ((q[2, 1] - q[0, 1]) * (xs - q[2, 0]) + (q[0, 0] - q[2, 0]) * (ys - q[2, 1])) / den
    c = 1 - a - b; ins = (a >= -0.05) & (b >= -0.05) & (c >= -0.05)
    for buf, kk in ((Xb, 0), (Yb, 1)): buf[ys[ins], xs[ins]] = (a * p[0, kk] + b * p[1, kk] + c * p[2, kk])[ins]
    Zb[ys[ins], xs[ins]] = np.minimum(Zb[ys[ins], xs[ins]], (a * p[0, 2] + b * p[1, 2] + c * p[2, 2])[ins])
    Cb[ys[ins], xs[ins]] = True
tt, pp, AA = wave_terms(Xb, Yb, Zb)
F = 1 + 0.22 * (AA / AMAX) * np.cos(pp - 0.9) - 0.05 * tt        # гребни волн светлее, ложбины темнее
F = np.where(Cb, F, 1.0)
F = np.asarray(Image.fromarray(F.astype(np.float32), "F").resize((2048, 2048), Image.BILINEAR))
a = np.asarray(Image.open(S + "np/long01_diffuse.png").convert("RGBA")).astype(np.float32) / 255
lum = a[..., :3] @ np.array([0.3, 0.59, 0.11]); al = a[..., 3]
lo, hi = np.percentile(lum[al > 0.5], [3, 97]); n = np.clip((lum - lo) / (hi - lo), 0, 1)
stops = np.array([0.0, 0.3, 0.55, 0.8, 1.0])
cols = np.array([[112, 94, 74], [160, 141, 116], [197, 180, 152], [222, 207, 181], [240, 229, 208]], np.float32) / 255
rgb = np.stack([np.interp(n, stops, cols[:, c]) for c in range(3)], -1) * F[..., None]
# срез на уровне плеч: рваный край кончиков (у каждой «пряди»-столбца своя длина)
from scipy import ndimage as ndi
Zf = np.where(Cb, Zb, np.nan)
# непокрытые тексели: значение ближайшего покрытого (чтобы на границах развёртки не было ложной кромки)
ii = ndi.distance_transform_edt(~Cb, return_distances=False, return_indices=True)
Zf = Zb[ii[0], ii[1]]
Z2 = np.asarray(Image.fromarray(Zf.astype(np.float32), "F").resize((2048, 2048), Image.BILINEAR))
rng = np.random.default_rng(7)
col_n = np.convolve(rng.random(2048 + 8), np.ones(3) / 3, mode="same")[4:-4]
tip = sm((Z2 - (Z_END - 0.03) - 0.03 * col_n[None, :]) / 0.012)
al = al * tip
res = np.dstack([np.clip(rgb, 0, 1), al])
Image.fromarray((res * 255).round().astype(np.uint8), "RGBA").save(S + "np/hair_bob.png")
hi_img = bpy.data.images.load(S + "np/hair_bob.png"); hi_img.alpha_mode = 'STRAIGHT'; hi_img.colorspace_settings.name = 'sRGB'; hi_img.pack()
for nd in hair.data.materials[0].node_tree.nodes:
    if nd.type == 'TEX_IMAGE': nd.image = hi_img
bpy.ops.wm.save_as_mainfile(filepath=S + out); print("bob ok", len(me.vertices))
