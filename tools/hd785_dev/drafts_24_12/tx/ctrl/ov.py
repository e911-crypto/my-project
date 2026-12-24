# наложение контуров узла на виды 9JB03529: ov.py blend вид(K|Y|Z|S) out.png [исключить regex]
import bpy, sys, re, numpy as np, time
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from PIL import Image
from scipy import ndimage as nd
S = '/tmp/claude-0/s/980377828174/scratchpad/w520/tx/'
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); vw = sys.argv[2]; ex = re.compile(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4] else None
im = np.array(Image.open(S + 'v_%s.png' % vw).convert('L')); H, W = im.shape; k = 0.9555
X, Y = np.meshgrid(np.arange(W), np.arange(H)); X = X.ravel().astype(float); Y = Y.ravel().astype(float)
# лучи: начало и направление в осях u, v, w (мм)
if vw == 'K': u, v = (X - 364) / k * 0.993, (582 - Y) / k; O = np.stack([u, v, u * 0 + 900], 1); D = (0, 0, -1)
if vw == 'Y': u, v = (1152 - X) / k, (598 - Y) / k; O = np.stack([u, v, u * 0 - 900], 1); D = (0, 0, 1)
if vw == 'Z': w, v = (X - 642) / k, (597 - Y) / k; O = np.stack([w * 0 - 900, v, w], 1); D = (1, 0, 0)
if vw == 'S': w, v = -(X - 642) / k, (582 - Y) / k; O = np.stack([w * 0 + 1500, v, w], 1); D = (-1, 0, 0)
bl = lambda q: np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1)
Vs, Fs, Id, n0, names = [], [], [], 0, []
bpy.context.view_layer.update()
for o in bpy.data.objects:
    if o.type != 'MESH' or (ex and ex.search(o.name)): continue
    me = o.data; me.calc_loop_triangles(); a = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', a); a = a.reshape(-1, 3); M = np.array(o.matrix_world); a = (a @ M[:3, :3].T + M[:3, 3]) * 1000
    t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); Vs.append(a); Fs.append(t.reshape(-1, 3) + n0); Id.append(np.full(len(t) // 3, len(names))); names.append(o.name); n0 += len(a)
Vs, Fs, Id = np.vstack(Vs), np.vstack(Fs), np.concatenate(Id); print('треугольников', len(Fs)); t0 = time.time()
T = BVHTree.FromPolygons(Vs.tolist(), Fs.tolist(), all_triangles=True); del Fs; print('BVH %.0f c' % (time.time() - t0))
lo, hi = Vs.min(0) - 3, Vs.max(0) + 3; B = bl(O); d = Vector((D[0], -D[2], D[1])); ax = int(np.argmax(np.abs(np.array(d)))); ok = np.ones(len(B), bool)
for i in range(3):
    if i != ax: ok &= (B[:, i] > lo[i]) & (B[:, i] < hi[i])
idx = np.full(len(B), -1); dep = np.full(len(B), 9e3); nor = np.zeros((len(B), 3))
for i in np.nonzero(ok)[0]:
    p, n, f, s = T.ray_cast(Vector(B[i]), d)
    if f is not None: idx[i] = Id[f]; dep[i] = s; nor[i] = n
idx, dep, nor = idx.reshape(H, W), dep.reshape(H, W), nor.reshape(H, W, 3); print('лучи %.0f c' % (time.time() - t0)); np.savez_compressed(S + 'ctrl/ov_%s.npz' % vw, idx=idx, dep=dep, nor=nor, names=np.array(names))
E = np.zeros((H, W), bool)
for sh in ((0, 1), (1, 0)):
    a, b = (slice(0, H - sh[0]), slice(0, W - sh[1])), (slice(sh[0], H), slice(sh[1], W)); E[a] |= (idx[a] != idx[b]) | (np.abs(dep[a] - dep[b]) > 4) | ((nor[a] * nor[b]).sum(-1) < 0.75)
E &= (idx >= 0) | nd.binary_dilation(idx >= 0)
g = np.stack([im] * 3, -1).astype(int); g = 255 - (255 - g) * 6 // 10; g[E] = (230, 0, 0); Image.fromarray(g.astype(np.uint8)).save(sys.argv[3])
dt = nd.distance_transform_edt(im > 128) / k; par = {}
for i in np.unique(idx[idx >= 0]):
    m = E & (idx == i)
    if m.sum() > 60: par.setdefault(names[i].split('@')[0] + '@' + names[i].split('@')[1], []).append(dt[m])
for q, v in sorted(par.items()):
    v = np.concatenate(v); print('%-46s точек %5d медиана %.1f p80 %.1f мм' % (q, len(v), np.median(v), np.percentile(v, 80)))
