"""Вырезать из слитой модели .glb отдельные детали (связные острова), целиком лежащие в заданных коробках: старые дворники, заготовки кондиционеров.
Геометрия остального и материалы не меняются — переписываются только списки граней.
python3 glb_cut.py list <файл> x0,y0,z0,x1,y1,z1 …          — что лежит в коробках
python3 glb_cut.py cut  <файл> <куда> [mat=a,b] x0,…        — вырезать (mat — только эти материалы)"""
import sys, json, struct, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
CT = {5120: 'i1', 5121: 'u1', 5122: 'i2', 5123: 'u2', 5125: 'u4', 5126: 'f4'}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def load(p):
    d = open(p, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; return json.loads(d[20:20 + n]), bytearray(d[28 + n:])
def acc(J, B, i):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); c = NC[a['type']]; t = np.dtype('<' + CT[a['componentType']]); st = v.get('byteStride', 0)
    if st and st != t.itemsize * c: return np.lib.stride_tricks.as_strided(np.frombuffer(B, t, offset=o, count=1), (a['count'], c), (st, t.itemsize)).copy()
    return np.frombuffer(bytes(B[o:o + a['count'] * c * t.itemsize]), t).reshape(-1, c)
def islands(V, F):
    _, k = np.unique(np.round(V * 2e4).astype(np.int64), axis=0, return_inverse=True); k = k.reshape(-1); G = k[F]; m = k.max() + 1
    e = np.concatenate([G[:, :2], G[:, 1:]]); _, l = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (m, m)), False); return l[G[:, 0]]
def prims(J, B):
    for ni, nd in enumerate(J['nodes']):
        if 'mesh' not in nd: continue
        M = np.eye(4)
        if 'matrix' in nd: M = np.array(nd['matrix']).reshape(4, 4).T
        else:
            if 'scale' in nd: M[:3, :3] = np.diag(nd['scale'])
            if 'rotation' in nd: x, y, z, w = nd['rotation']; M[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) @ M[:3, :3]
            if 'translation' in nd: M[:3, 3] = nd['translation']
        for p in J['meshes'][nd['mesh']]['primitives']:
            V = acc(J, B, p['attributes']['POSITION']).astype('f8'); V = V @ M[:3, :3].T + M[:3, 3]; F = acc(J, B, p['indices']).reshape(-1, 3).astype('i8') if 'indices' in p else np.arange(len(V)).reshape(-1, 3); yield nd.get('name', ''), p, J['materials'][p['material']]['name'] if 'material' in p else '', V, F
def inside(V, F, L, bx):
    n = L.max() + 1; lo = np.full((n, 3), 1e9); hi = -lo; q = V[F]
    for k in range(3): np.minimum.at(lo, L, q[:, k]); np.maximum.at(hi, L, q[:, k])
    ok = np.zeros(n, bool)
    for b in bx: ok |= (lo >= b[:3]).all(1) & (hi <= b[3:]).all(1)
    return ok, lo, hi
if __name__ == '__main__':
    mode, src = sys.argv[1:3]; rest = sys.argv[3:]; dst = rest.pop(0) if mode == 'cut' else None; mats = None
    if rest and rest[0].startswith('mat='): mats = rest.pop(0)[4:].split(',')
    bx = [np.array([float(v) for v in r.split(',')]) for r in rest]; J, B = load(src); tot = 0
    for nm, p, mt, V, F in prims(J, B):
        if mats and not any(mt.startswith(m) for m in mats): continue
        L = islands(V, F); ok, lo, hi = inside(V, F, L, bx)
        if not ok.any(): continue
        if mode == 'list':
            for i in np.nonzero(ok)[0]: print(nm, mt, 'граней', int((L == i).sum()), 'от', lo[i].round(3).tolist(), 'до', hi[i].round(3).tolist())
            continue
        a = J['accessors'][p['indices']]; keep = F[~ok[L]]; tot += len(F) - len(keep); t = np.dtype('<' + CT[a['componentType']]); v = J['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); w = keep.reshape(-1).astype(t).tobytes(); B[o:o + len(w)] = w; a['count'] = keep.size
        for k in ('min', 'max'): a.pop(k, None)
    if mode == 'cut':
        js = json.dumps(J, separators=(',', ':'), ensure_ascii=False).encode(); js += b' ' * (-len(js) % 4); B += b'\0' * (-len(B) % 4)
        open(dst, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(B)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(B), 0x004E4942) + bytes(B)); print('вырезано граней', tot)
