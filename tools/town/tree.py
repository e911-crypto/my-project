# tree.py — деревья и кусты городка из сканов Poly Haven (CC0): прореженная листва и ствол, три уровня подробности. python3 tree.py <имя>
import bpy, numpy as np, json, sys, os
S = os.environ['S']; D = S + '/ph/src/'; O = S + '/ph/out/'
NT = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}; CT = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
def load(n):
    j = json.load(open(f'{D}{n}/{n}.gltf')); B = [np.fromfile(D + n + '/' + b['uri'], 'u1') for b in j['buffers']]
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; dt = np.dtype(CT[a['componentType']]); k = NT[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', dt.itemsize * k)
        if st == dt.itemsize * k: return np.frombuffer(B[v['buffer']], dt, a['count'] * k, o).reshape(-1, k)
        return np.stack([np.frombuffer(B[v['buffer']][o + q * st:].tobytes(), dt, k) for q in range(a['count'])])
    r = []
    for nd in j['nodes']:
        if 'mesh' not in nd: continue
        t = np.array(nd.get('translation', [0, 0, 0])); s = np.array(nd.get('scale', [1, 1, 1]))
        for p in j['meshes'][nd['mesh']]['primitives']:
            r.append({'node': nd['name'], 'mat': j['materials'][p['material']]['name'], 'v': acc(p['attributes']['POSITION']) * s + t, 'n': acc(p['attributes']['NORMAL']), 'uv': acc(p['attributes']['TEXCOORD_0']), 'f': acc(p['indices']).reshape(-1, 3).astype(np.int64)})
    return r
def comps(f, nv):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    e = np.vstack([f[:, :2], f[:, 1:]]); return connected_components(coo_matrix((np.ones(len(e), 'u1'), (e[:, 0], e[:, 1])), (nv, nv)), directed=False)[1]
def weld(p):
    k = np.round(p['v'] * 1e5).astype(np.int64); _, i, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); return inv.reshape(-1)
if __name__ == '__main__':
    n = sys.argv[1]; P = load(n)
    for p in P:
        w = weld(p); c = comps(w[p['f']], w.max() + 1); fc = c[w[p['f'][:, 0]]]; u, cnt = np.unique(fc, return_counts=True); print(p['node'], p['mat'], 'тр', len(p['f']), 'верш', len(p['v']), 'частей', len(u), 'тр/часть', np.percentile(cnt, [5, 50, 95]).tolist(), 'габарит', p['v'].min(0).round(2).tolist(), p['v'].max(0).round(2).tolist())
