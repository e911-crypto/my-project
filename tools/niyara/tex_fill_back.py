"""Кожа низа спины и верха ягодиц (открылась после понижения пояса лосин): в текстуре там растянутые полосы (участок не был
виден на исходных кадрах). Каждый тексель области получает кожу с той же спины выше (z-источник — «зеркальная плитка»
высотой TILE над Z1), с плавным краем; материал-источник — по попаданию луча. python tex_fill_back.py -- src.blend
(env Z0, Z1, TILE, XMAX; пишет *_albedo_fill.png и переключает материалы)"""
import bpy, sys, os, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d)); S = "/tmp/claude-0/s/704453742176/scratchpad/"
Z0, Z1, TILE, XMAX, SIDE, FADE = E("Z0", 0.90), E("Z1", 1.155), E("TILE", 0.06), E("XMAX", 0.24), E("SIDE", 1.0), E("FADE", 0.02)
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; me.calc_loop_triangles()
co = np.array([v.co[:] for v in me.vertices]); uvd = np.array([d.uv[:] for d in me.uv_layers["UVMap"].data]); yc = 0.05
tris = [(t.vertices[:], t.loops[:], t.material_index) for t in me.loop_triangles]
bvh = BVHTree.FromPolygons(co.tolist(), [t[0] for t in tris]); TL = np.array([t[1] for t in tris]); TM = np.array([t[2] for t in tris])
def img_of(mi):
    for nd in me.materials[mi].node_tree.nodes:
        if nd.type == 'TEX_IMAGE' and nd.image and "albedo" in nd.image.name: return nd
IMG = {}
for mi in (4, 6):
    nd = img_of(mi); im = nd.image; w, h = im.size; IMG[mi] = [nd, np.array(im.pixels[:], np.float32).reshape(h, w, 4), w, h]
SRC = {mi: IMG[mi][1].copy() for mi in IMG}
def sample(mi, u, v):
    A, w, h = SRC[mi], IMG[mi][2], IMG[mi][3]; x = np.clip(u * w - 0.5, 0, w - 1.001); y = np.clip(v * h - 0.5, 0, h - 1.001); x0 = x.astype(int); y0 = y.astype(int); fx = (x - x0)[:, None]; fy = (y - y0)[:, None]
    return (A[y0, x0] * (1 - fx) + A[y0, x0 + 1] * fx) * (1 - fy) + (A[y0 + 1, x0] * (1 - fx) + A[y0 + 1, x0 + 1] * fx) * fy
# сетка источника: луч сзади (−Y) в точке (x, z) → материал и UV
g = 0.001; xs = np.arange(-XMAX - 0.01, XMAX + 0.011, g); SZ = E("SRCZ", Z1 + FADE); zs = np.arange(SZ, SZ + TILE + 0.002, g); GU = np.full((len(xs), len(zs), 2), np.nan); GM = np.full((len(xs), len(zs)), -1)
for i, x in enumerate(xs):
    for j, z in enumerate(zs):
        hit, nrm, fi, d = bvh.ray_cast(Vector((x, 0.6 * SIDE, z)), Vector((0, -SIDE, 0)))
        if hit is None or TM[fi] not in (4, 6): continue
        vi = [tris[fi][0][k] for k in range(3)]; P3 = co[vi]; T = np.c_[P3[1] - P3[0], P3[2] - P3[0]]; bc = np.linalg.lstsq(T, np.array(hit) - P3[0], rcond=None)[0]
        GU[i, j] = uvd[TL[fi, 0]] * (1 - bc.sum()) + uvd[TL[fi, 1]] * bc[0] + uvd[TL[fi, 2]] * bc[1]; GM[i, j] = TM[fi]
print("источник: %d точек сетки из %d" % (int((GM >= 0).sum()), GM.size))
sm = lambda x, a_, b_: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a_) / (b_ - a_), 0, 1)); nfill = {4: 0, 6: 0}
for k, (vi, li, mi) in enumerate(tris):
    if mi not in (4, 6): continue
    P3 = co[list(vi)]
    fn_ = np.cross(P3[1] - P3[0], P3[2] - P3[0]); fn_ = fn_ / (np.linalg.norm(fn_) + 1e-12)
    if fn_[1] * SIDE < E("NYMIN", -0.05) or P3[:, 2].max() < Z0 or P3[:, 2].min() > Z1 + FADE or np.abs(P3[:, 0]).min() > XMAX: continue
    U = uvd[list(li)]; nd, A, w, h = IMG[mi]; px_ = U * [w, h]; lo = np.floor(px_.min(0)).astype(int); hi = np.ceil(px_.max(0)).astype(int)
    X, Y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1)); Q = np.c_[X.ravel() + 0.5, Y.ravel() + 0.5]
    T = np.c_[px_[1] - px_[0], px_[2] - px_[0]]
    if abs(np.linalg.det(T)) < 1e-9: continue
    bc = np.linalg.solve(T, (Q - px_[0]).T).T; inn = (bc >= -0.02).all(1) & (bc.sum(1) <= 1.02)
    if not inn.any(): continue
    Q, bc = Q[inn], bc[inn]; p3 = P3[0] + bc[:, :1] * (P3[1] - P3[0]) + bc[:, 1:2] * (P3[2] - P3[0])
    wgt = sm(p3[:, 2], Z0, Z0 + 0.02) * (1 - sm(p3[:, 2], Z1, Z1 + FADE)) * (1 - sm(np.abs(p3[:, 0]), XMAX - 0.03, XMAX))
    m_ = wgt > 1e-3
    if not m_.any(): continue
    Q, p3, wgt = Q[m_], p3[m_], wgt[m_]; dz = np.abs(Z1 + FADE - p3[:, 2]); tri_ = TILE - np.abs((dz % (2 * TILE)) - TILE); zsrc = SZ + tri_
    ii = np.clip(np.round((p3[:, 0] - xs[0]) / g).astype(int), 0, len(xs) - 1); jj = np.clip(np.round((zsrc - zs[0]) / g).astype(int), 0, len(zs) - 1)
    out = A[Q[:, 1].astype(int).clip(0, h - 1), Q[:, 0].astype(int).clip(0, w - 1)].copy(); col = np.zeros((len(Q), 4), np.float32); ok = np.zeros(len(Q), bool)
    for sm_i in (4, 6):
        s_ = GM[ii, jj] == sm_i
        if s_.any(): uv_ = GU[ii[s_], jj[s_]]; col[s_] = sample(sm_i, uv_[:, 0], uv_[:, 1]); ok[s_] = True
    wgt = wgt * ok; out = out * (1 - wgt[:, None]) + col * wgt[:, None]
    A[Q[:, 1].astype(int).clip(0, h - 1), Q[:, 0].astype(int).clip(0, w - 1)] = out; nfill[mi] += int((wgt > 0.5).sum())
print("заполнено текселей: торс %d, ноги %d" % (nfill[4], nfill[6]))
for mi, (nd, A, w, h) in IMG.items():
    fn = S + "reom/%s_f%s.png" % (nd.image.name.split(".")[0].split("_f")[0], os.environ.get("TAG", "1")); im = bpy.data.images.new(os.path.basename(fn), w, h); im.pixels[:] = A.ravel(); im.filepath_raw = fn; im.file_format = 'PNG'; im.save(); nd.image = im
bpy.ops.wm.save_as_mainfile(filepath=a[1] if len(a) > 1 else a[0])
