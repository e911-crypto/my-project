# запись glb: список сеток {имя: [(материал, v, n, uv, col u8, f)]}
import numpy as np, json, struct
def write(path, meshes, xf=None):
    J = {'asset': {'version': '2.0', 'generator': 'town'}, 'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [], 'materials': [], 'accessors': [], 'bufferViews': [], 'buffers': [{}]}; B = bytearray(); M = {}
    def add(a, typ, tgt, mm=False):
        while len(B) % 4: B.append(0)
        J['bufferViews'].append({'buffer': 0, 'byteOffset': len(B), 'byteLength': a.nbytes, 'target': tgt}); B.extend(a.tobytes()); ct = {'f4': 5126, 'u4': 5125, 'u1': 5121}[a.dtype.str[1:]]
        A = {'bufferView': len(J['bufferViews']) - 1, 'componentType': ct, 'count': a.size if typ == 'SCALAR' else len(a), 'type': typ}
        if ct == 5121: A['normalized'] = True
        if mm: A['min'] = a.min(0).tolist(); A['max'] = a.max(0).tolist()
        J['accessors'].append(A); return len(J['accessors']) - 1
    for name, prims in meshes.items():
        P = []
        for mat, v, n, uv, col, f in prims:
            if mat not in M: M[mat] = len(M); J['materials'].append({'name': mat, 'doubleSided': True, 'pbrMetallicRoughness': {}})
            at = {'POSITION': add(v.astype('<f4'), 'VEC3', 34962, True), 'NORMAL': add(n.astype('<f4'), 'VEC3', 34962)}
            if uv is not None: at['TEXCOORD_0'] = add(uv.astype('<f4'), 'VEC2', 34962)
            if col is not None: at['COLOR_0'] = add(col.astype('u1'), 'VEC4', 34962)
            P.append({'attributes': at, 'indices': add(f.reshape(-1).astype('<u4'), 'SCALAR', 34963), 'material': M[mat]})
        J['meshes'].append({'name': name, 'primitives': P}); J['nodes'].append({'name': name, 'mesh': len(J['meshes']) - 1}); J['scenes'][0]['nodes'].append(len(J['nodes']) - 1)
    while len(B) % 4: B.append(0)
    J['buffers'][0]['byteLength'] = len(B); js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(B)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(B), 0x004E4942) + bytes(B))
