"""Убрать из материала резины (g2) мелочь, свёрнутую в точку у оси (r < 0,69): кольца и колпачки уже есть в rim_game.py"""
import sys, json, struct, os, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbread import G as Rd
for nm in ("front", "outer", "inner"):
    f = "%s/hd785_v2_wheel_%s.glb" % (sys.argv[1], nm); R = Rd(f); J = R.J; NB = bytearray(); BV = []; AC = []
    def put(arr, ct, ty, tgt, mm):
        while len(NB) % 4: NB.append(0)
        BV.append({"buffer": 0, "byteOffset": len(NB), "byteLength": arr.nbytes, "target": tgt}); NB.extend(arr.tobytes()); e = {"bufferView": len(BV) - 1, "componentType": ct, "count": len(arr) if ty != "SCALAR" else arr.size, "type": ty}
        if mm: e["min"] = [float(x) for x in arr.min(0)]; e["max"] = [float(x) for x in arr.max(0)]
        AC.append(e); return len(AC) - 1
    for p in J['meshes'][0]['primitives']:
        V = R.acc(p['attributes']['POSITION']); N = R.acc(p['attributes']['NORMAL']); I = R.acc(p['indices']).reshape(-1, 3).astype('i8'); n0 = len(I)
        if J['materials'][p['material']]['name'] == 'g2': r = np.hypot(V[:, 1], V[:, 2]); I = I[~(r[I] < 0.69).all(1)]
        u, iv = np.unique(I, return_inverse=True); V, N, I = V[u].astype('f4'), N[u].astype('f4'), iv.reshape(-1).astype('u4'); print(nm, n0, '→', len(I) // 3)
        p['attributes'] = {"POSITION": put(V, 5126, "VEC3", 34962, True), "NORMAL": put(N, 5126, "VEC3", 34962, False)}; p['indices'] = put(I, 5125, "SCALAR", 34963, False)
    J['bufferViews'], J['accessors'] = BV, AC; NB += b'\0' * (-len(NB) % 4); J['buffers'] = [{"byteLength": len(NB)}]; js = json.dumps(J, ensure_ascii=False).encode(); js += b' ' * (-len(js) % 4)
    open(f + ".tmp", 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(NB)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(NB), b'BIN\0') + bytes(NB)); os.replace(f + ".tmp", f)
