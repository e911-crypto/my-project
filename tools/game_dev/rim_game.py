"""Обод самосвала для игры: кольца, диск и вентиль — заново из модуля hd785_wheel (96 граней по окружности, ровные нормали);
убраны гайки-образцы, свёрнутые в точку у оси колеса (настоящие стоят на ступицах). python3 rim_game.py <папка v2>"""
import sys, json, struct, math, os
sys.path.insert(0, '/home/user/my-project/tools/blender'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy, bmesh
import hd785_wheel as W
from glbread import G as Rd
V2 = sys.argv[1]; bpy.ops.wm.read_factory_settings(use_empty=True)
class MM(dict):
    def __missing__(s, k): s[k] = bpy.data.materials.new(k); return s[k]
M = MM(); W._tire = lambda *a, **k: None; W._nuts = lambda *a, **k: None
so = W._solid
W._solid = lambda coll, tag, pn, pts, mat, sx=1, seg=72, smooth=40, rho=W.STEEL, mass=None: so(coll, tag, pn, pts, mat, sx, 96, smooth, rho, mass)
def arrays(o, ang=35):
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-5); bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.3), verts=bm.verts[:], edges=bm.edges[:], delimit=set()); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(ang)); q = bpy.data.objects.new("q", me); bpy.context.scene.collection.objects.link(q)
    w = q.modifiers.new("w", 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 80; dg = bpy.context.evaluated_depsgraph_get(); m = bpy.data.meshes.new_from_object(q.evaluated_get(dg)); m.calc_loop_triangles(); n = len(m.loop_triangles)
    v = np.empty(len(m.vertices) * 3, 'f4'); m.vertices.foreach_get('co', v); v = v.reshape(-1, 3); tl = np.empty(n * 3, 'i4'); m.loop_triangles.foreach_get('loops', tl); lv = np.empty(len(m.loops), 'i4'); m.loops.foreach_get('vertex_index', lv); cn = np.empty(len(m.loops) * 3, 'f4'); m.corner_normals.foreach_get('vector', cn)
    A, N = v[lv[tl]], cn.reshape(-1, 3)[tl]; g = lambda q: np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1); return g(A), g(N)
for nm, kind in (("front", "front"), ("outer", "rear"), ("inner", "inner")):
    c = bpy.data.collections.new(kind); bpy.context.scene.collection.children.link(c); W.build_wheel(c, kind, M, W.R_TIRE, W.W_TIRE); bpy.context.view_layer.update(); S = {"yel": [[], []], "dark": [[], []]}
    for o in list(c.all_objects):
        if o.type not in ('MESH', 'CURVE') or (o.type == 'MESH' and not len(o.data.vertices)): continue
        A, N = arrays(o); r = np.hypot(A[:, 1], A[:, 2]).reshape(-1, 3).mean(1); 
        if o.name.startswith("wheel_oring"): continue      # кольцо внутри канавки, снаружи не видно
        d = np.repeat((r <= 0.585) & (kind == "front"), 3); print(nm, o.name[:30], len(r), "r %.3f…%.3f" % (r.min(), r.max()), "x %.3f…%.3f" % (A[:, 0].min(), A[:, 0].max()))
        for k, q in (("yel", ~d), ("dark", d)): S[k][0].append(A[q]); S[k][1].append(N[q])
    f = "%s/hd785_v2_wheel_%s.glb" % (V2, nm); R = Rd(f); J, B = R.J, bytearray(R.B); mats = [m['name'] for m in J['materials']]; pr = J['meshes'][0]['primitives']; keep = [p for p in pr if mats[p['material']] == 'g2']; tpl = {mats[p['material']]: p for p in pr}
    def put(arr, tgt):
        while len(B) % 4: B.append(0)
        J['bufferViews'].append({"buffer": 0, "byteOffset": len(B), "byteLength": arr.nbytes, "target": tgt}); B.extend(arr.tobytes()); return len(J['bufferViews']) - 1
    def ac(arr, ct, ty, tgt, mm=False):
        e = {"bufferView": put(arr, tgt), "componentType": ct, "count": len(arr) if ty != "SCALAR" else arr.size, "type": ty}
        if mm: e["min"] = [float(x) for x in arr.min(0)]; e["max"] = [float(x) for x in arr.max(0)]
        J['accessors'].append(e); return len(J['accessors']) - 1
    for k, mn in (("yel", "g5"), ("dark", "f2")):
        V = np.vstack(S[k][0]) if S[k][0] else np.zeros((0, 3))
        if not len(V): continue
        N = np.vstack(S[k][1]); fn = np.cross(V[1::3] - V[0::3], V[2::3] - V[0::3]); I = np.arange(len(V)).reshape(-1, 3); bad = (fn * (N[0::3] + N[1::3] + N[2::3])).sum(1) < 0; I[bad] = I[bad][:, [0, 2, 1]]; I = I[np.linalg.norm(fn, axis=1) > 1e-10]
        key = np.hstack([np.round(V / 1e-5), np.round(N * 100)]).astype('i8'); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); V, N = V[first].astype('f4'), N[first].astype('f4'); N /= np.linalg.norm(N, axis=1)[:, None]; I = inv[I].astype('u4')
        keep.append({"attributes": {"POSITION": ac(V, 5126, "VEC3", 34962, True), "NORMAL": ac(N, 5126, "VEC3", 34962)}, "indices": ac(I.reshape(-1), 5125, "SCALAR", 34963), "material": tpl[mn]['material'], "mode": 4}); print("  ", nm, k, "граней", len(I), "перевёрнуто", int(bad.sum()))
    J['meshes'][0]['primitives'] = keep
    # собрать буфер заново: только используемые данные
    use = sorted({x for p in keep for x in list(p['attributes'].values()) + [p['indices']]}); NB = bytearray(); BV = []; AC = []; mp = {}
    for i in use:
        a = dict(J['accessors'][i]); v = J['bufferViews'][a['bufferView']]; Rr = Rd.__new__(Rd); Rr.J, Rr.B = J, bytes(B); arr = Rr.acc(i)
        while len(NB) % 4: NB.append(0)
        BV.append({"buffer": 0, "byteOffset": len(NB), "byteLength": arr.nbytes, "target": v.get('target', 34962)}); NB.extend(arr.tobytes()); a['bufferView'] = len(BV) - 1; a.pop('byteOffset', None); mp[i] = len(AC); AC.append(a)
    for p in keep: p['attributes'] = {k: mp[x] for k, x in p['attributes'].items()}; p['indices'] = mp[p['indices']]
    J['bufferViews'], J['accessors'] = BV, AC; NB += b'\0' * (-len(NB) % 4); J['buffers'] = [{"byteLength": len(NB)}]
    js = json.dumps(J, ensure_ascii=False).encode(); js += b' ' * (-len(js) % 4); out = struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(NB)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(NB), b'BIN\0') + bytes(NB); open(f + ".tmp", 'wb').write(out); os.replace(f + ".tmp", f); print(nm, "байт", len(out))
