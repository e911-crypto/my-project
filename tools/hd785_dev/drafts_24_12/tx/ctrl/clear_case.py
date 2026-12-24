# глубина деталей узла в литьё соседа (unit.blend): вершины моих деталей внутри корпуса
import bpy, sys, numpy as np, collections
from mathutils.bvhtree import BVHTree
from mathutils import Vector
def load(f, names=None):
    with bpy.data.libraries.load(f) as (a, b): b.objects = [n for n in a.objects if names is None or n.startswith(names)]
    return [o for o in b.objects if o and o.type == 'MESH']
case = load('../case/unit.blend', ('tx_case@', 'tx_rear_case@', 'tx_out_cover@')); mine = load('ctrl.blend')
def wv(o):
    m = np.array(o.matrix_world if o.parent else o.matrix_basis); v = np.empty(len(o.data.vertices)*3, np.float32); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); v = v@m[:3,:3].T+m[:3,3]; return np.c_[v[:,0], v[:,2], -v[:,1]]*1e3
T = []
for o in case:
    X = wv(o); me = o.data; me.calc_loop_triangles(); F = np.empty(len(me.loop_triangles)*3, np.int32); me.loop_triangles.foreach_get('vertices', F); T.append((o.name.split('@')[0], BVHTree.FromPolygons(X.tolist(), F.reshape(-1,3).tolist()), X.min(0), X.max(0)))
DR = [Vector(d).normalized() for d in ((.61,.53,.59),(-.71,.33,.62),(.23,-.81,.54),(.41,.37,-.83),(-.52,-.63,-.58))]
def inside(t, p):
    k = 0
    for d in DR:
        n = 0; q = Vector(p)
        while True:
            h = t.ray_cast(q, d)
            if h[0] is None: break
            n += 1; q = h[0] + d*1e-3
        k += n % 2
    return k >= 4
res = collections.defaultdict(list); gap = {}
for o in mine:
    X = wv(o); k = max(1, len(X)//1500); Xs = X[::k]
    for nm, t, lo, hi in T:
        s = Xs[((Xs > lo-30) & (Xs < hi+30)).all(1)]
        if not len(s): continue
        ds = [(t.find_nearest(Vector(p))[3], p) for p in s]; key = (o.name, nm)
        ins = [(d, p) for d, p in ds if d > .3 and inside(t, p)]
        if ins: d, p = max(ins, key=lambda q: q[0]); res[key] = [round(float(d),1), [round(float(x),1) for x in p], len(ins), len(s)]
        else: gap[key] = round(float(min(ds, key=lambda q: q[0])[0]), 1)
for k, v in sorted(res.items(), key=lambda q: -q[1][0]): print('IN %5.1f' % v[0], k[0].replace('@F3300-0080', ' ')[:62], 'x', k[1], v[1], '%d/%d' % (v[2], v[3]))
print('GAP', '; '.join('%s %s %.1f' % (k[0].replace('@F3300-0080', ' ')[:44], k[1], g) for k, g in sorted(gap.items(), key=lambda q: q[1]) if k[0].startswith(('wiring', 'tube', 'speed', 'clip', 'oil_pan', 'filter_case', 'ecmv')) )[:2500])
