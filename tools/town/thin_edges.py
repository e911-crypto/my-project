# Убрать у зданий боковые грани накладок на стыках панелей: полоска 4…12 мм тоньше точки экрана и на фасаде даёт рваный белый пунктир. python3 -I thin_edges.py <файл.glb> …
import json, struct, sys, os, numpy as np
MATS = ('bld_seam', 'bld_panel_grey', 'bld_panel_blue')
for f in sys.argv[1:]:
    d = bytearray(open(f, 'rb').read()); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n]); B0 = 28 + n; tot = 0; al = 0
    def info(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; return a, B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0), v.get('byteStride', 0)
    for m in j['meshes']:
        for p in m['primitives']:
            if j['materials'][p['material']]['name'].split('.')[0] not in MATS: continue
            a, o, st = info(p['attributes']['POSITION']); P = np.frombuffer(d, '<f4', a['count'] * 3, o).reshape(-1, 3) if st in (0, 12) else np.stack([np.frombuffer(d, '<f4', 3, o + i * st) for i in range(a['count'])])
            a, o, _ = info(p['indices']); t = np.uint32 if a['componentType'] == 5125 else np.uint16; I = np.frombuffer(d, t, a['count'], o).reshape(-1, 3).copy(); q = P[I]
            e = np.stack([np.linalg.norm(q[:, k] - q[:, (k + 1) % 3], axis=1) for k in range(3)], 1); s = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1); h = s / np.maximum(e.max(1), 1e-9); k = (h > 1e-6) & (h < 0.0135) & (e.max(1) > 0.25)
            I[k] = I[k][:, :1]; d[o:o + I.nbytes] = I.tobytes(); tot += int(k.sum()); al += len(I)
    print(os.path.basename(f), 'граней убрано', tot, 'из', al)
    if tot: open(f + '.tmp', 'wb').write(d); os.replace(f + '.tmp', f)
