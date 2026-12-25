"""Задний мост — отдельной частью: python3 split_axle.py <папка v2> [--go]. Связные куски сетки рамы, целиком лежащие у оси задних колёс, уходят в hd785_v2_axle*.glb (мост) и hd785_v2_rhub_L/R*.glb (ступица, водило, шпильки, гайки — вращаются с колесом), начало — центр оси; остальное остаётся в chassis.
Передние ступицы hub_L/R делятся так же: fhub_L/R — то, что вращается (тарелка, шпильки, гайки, крышка), hub_L/R — кулак и тормоз. |x| >= 1,305 сзади и >= 2,013 спереди — по списку деталей двойника (lt_names.py)."""
import sys, os, json, struct, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
D = sys.argv[1]; GO = '--go' in sys.argv; ORG = np.array([0, 1.345, -2.10])
def rd(f):
    b = open(f, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n]), b[20 + n + 8:]
CT = {5120: 'i1', 5121: 'u1', 5122: 'i2', 5123: 'u2', 5125: 'u4', 5126: 'f4'}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def acc(J, B, i):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; dt = np.dtype('<' + CT[a['componentType']]); c = NC[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', dt.itemsize * c)
    raw = np.frombuffer(B, 'u1', count=st * (a['count'] - 1) + dt.itemsize * c, offset=o); return np.lib.stride_tricks.as_strided(raw, (a['count'], dt.itemsize * c), (st, 1)).copy().view(dt).reshape(a['count'], c)
def inside(lo, hi):
    x = np.maximum(np.abs(lo[:, 0]), np.abs(hi[:, 0])); y0, y1, z0, z1 = lo[:, 1], hi[:, 1], lo[:, 2] + 2.10, hi[:, 2] + 2.10
    r = np.maximum(np.maximum(np.abs(y0 - 1.345), np.abs(y1 - 1.345)), np.maximum(np.abs(z0), np.abs(z1)))
    hub = (np.minimum(np.abs(lo[:, 0]), np.abs(hi[:, 0])) > 0.9) & (np.sign(lo[:, 0]) == np.sign(hi[:, 0])) & (r < 0.72)      # ступицы, тормоза, редукторы
    cas = (r < 0.80) & (y1 < 1.99)                                                                                       # картер моста с кронштейнами
    return hub | cas
def write(f, J, prims, name):
    out = {'asset': J['asset'], 'extensionsUsed': J.get('extensionsUsed', []), 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': name, 'mesh': 0}], 'materials': [], 'accessors': [], 'bufferViews': [], 'meshes': [{'name': name, 'primitives': []}]}
    if 'extensionsRequired' in J: out['extensionsRequired'] = J['extensionsRequired']
    buf = bytearray(); mm = {}
    def put(arr, a0, tgt):
        while len(buf) % 4: buf.append(0)
        off = len(buf); step = arr.itemsize * arr.shape[1]; pad = (-step) % 4 if tgt == 34962 else 0
        raw = arr.tobytes() if not pad else np.hstack([arr.copy().view('u1').reshape(len(arr), step), np.zeros((len(arr), pad), 'u1')]).tobytes(); buf.extend(raw)
        v = {'buffer': 0, 'byteOffset': off, 'byteLength': len(raw), 'target': tgt}
        if pad: v['byteStride'] = step + pad
        out['bufferViews'].append(v); q = {'bufferView': len(out['bufferViews']) - 1, 'componentType': a0['componentType'], 'count': len(arr), 'type': a0['type']}
        if a0.get('normalized'): q['normalized'] = True
        if a0['type'] == 'VEC3' and a0['componentType'] == 5126: q['min'] = arr.min(0).tolist(); q['max'] = arr.max(0).tolist()
        out['accessors'].append(q); return len(out['accessors']) - 1
    for mat, at, idx in prims:
        if mat not in mm: mm[mat] = len(out['materials']); out['materials'].append(J['materials'][mat])
        used, inv = np.unique(idx.ravel(), return_inverse=True)
        out['meshes'][0]['primitives'].append({'attributes': {k: put(v[used], a0, 34962) for k, (v, a0) in at.items()}, 'indices': put(inv.astype('<u4').reshape(-1, 1), {'componentType': 5125, 'type': 'SCALAR'}, 34963), 'material': mm[mat]})
    while len(buf) % 4: buf.append(0)
    out['buffers'] = [{'byteLength': len(buf)}]; js = json.dumps(out, ensure_ascii=False, separators=(',', ':')).encode()
    while len(js) % 4: js += b' '
    with open(f + '.tmp', 'wb') as h: h.write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(buf)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(buf), 0x004E4942) + bytes(buf))
    os.replace(f + '.tmp', f)
def split(src, org0, sel, sfx, keep):
    """sel(lo, hi) -> номер новой части у каждого куска сетки (0 — остаётся). org0 — начало исходной части."""
    f = os.path.join(D, 'hd785_v2_%s%s.glb' % (src, sfx)); J, B = rd(f); O = {}; tot = 0
    for p in J['meshes'][0]['primitives']:
        at = {k: (acc(J, B, i), J['accessors'][i]) for k, i in p['attributes'].items()}; I = acc(J, B, p['indices']).astype('i8').reshape(-1, 3); V = at['POSITION'][0].astype('f8') + org0
        _, w = np.unique(np.round(V * 2e4).astype('i8'), axis=0, return_inverse=True); w = w.ravel(); n = w.max() + 1; T = w[I]
        _, L = connected_components(coo_matrix((np.ones(len(T) * 2), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), shape=(n, n)), False); lt = L[T[:, 0]]; m = L.max() + 1
        lo = np.full((m, 3), 1e9); hi = np.full((m, 3), -1e9)
        for q in range(3): np.minimum.at(lo, lt, V[I[:, q]]); np.maximum.at(hi, lt, V[I[:, q]])
        s = sel(lo, hi)[lt]; tot += len(I)
        for g in np.unique(s):
            nm, org = keep[g]; k = s == g; a2 = dict(at); a2['POSITION'] = ((at['POSITION'][0].astype('f8') + org0 - org).astype('<f4'), at['POSITION'][1]); O.setdefault(nm, []).append((p['material'], a2, I[k]))
    print(src + sfx, 'граней', tot, {k: sum(len(q[2]) for q in v) for k, v in O.items()})
    if GO:
        for nm, pr in O.items(): write(os.path.join(D, 'hd785_v2_%s%s.glb' % (nm, sfx)), J, pr, 'v2_' + nm)
def rear(lo, hi):
    spin = np.minimum(np.abs(lo[:, 0]), np.abs(hi[:, 0])) >= 1.305
    return np.where(~inside(lo, hi), 0, np.where(~spin, 1, np.where(lo[:, 0] > 0, 2, 3)))
Z3 = np.zeros(3); done = os.path.exists(os.path.join(D, 'hd785_v2_axle.glb'))
assert not (GO and done), 'уже разделено'
for sfx in ('', '_L1', '_L2'):
    split('chassis', Z3, rear, sfx, [('chassis', Z3), ('axle', ORG), ('rhub_L', ORG), ('rhub_R', ORG)])
    for sd, sg in (('L', 1), ('R', -1)):
        c = np.array([2.1625 * sg, 1.345, 2.85]); split('hub_' + sd, c, lambda lo, hi: (np.minimum(np.abs(lo[:, 0]), np.abs(hi[:, 0])) >= 2.013).astype(int), sfx, [('hub_' + sd, c), ('fhub_' + sd, c)])
