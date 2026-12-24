import bpy, sys, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
for p in sys.argv[1:]:
    with bpy.data.libraries.load(p) as (a, b): b.objects = [n for n in a.objects if n.startswith('body_struct')]
    bpy.context.view_layer.update()
    for o in b.objects:
        me = o.data; n = len(me.vertices); V = np.empty(n*3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
        M = np.array(o.matrix_basis); V = V @ M[:3, :3].T + M[:3, 3]; V = np.c_[V[:, 0], V[:, 2], -V[:, 1]]
        E = np.empty(len(me.edges)*2, int); me.edges.foreach_get('vertices', E); E = E.reshape(-1, 2)
        k, L = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (n, n)), False)
        print('==', p.split('/')[-1], o.name, n, 'оболочек', k)
        for i in range(k):
            q = V[L == i]; lo, hi = q.min(0), q.max(0)
            if lo[0] > 0.45 and hi[0] < 0.98 and hi[0]-lo[0] > 0.012 and lo[1] < 3.6 and (hi[2] > 0.3 or lo[2] < -2.6) and hi[2]-lo[2] > 0.05 and hi[1]-lo[1] > 0.02:
                print('  %5d x %.3f…%.3f y %.3f…%.3f z %.3f…%.3f' % (len(q), lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
                if len(q) < 60 and hi[0]-lo[0] > 0.15:
                    m = q[q[:, 0] > hi[0]-0.02]; print('        z,y:', ' '.join('(%.2f %.3f)' % (z, y) for z, y in sorted({(round(c[2], 2), round(c[1], 3)) for c in m})))
