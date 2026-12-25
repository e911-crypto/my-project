"""Шина самосвала для игры: боковина — тело вращения с точными нормалями, протектор и литые надписи — из модуля hd785_wheel
(прежняя выгрузка ужимала всю шину одним Decimate до 17 тыс. граней: на боковине тёмные клинья, надписи не читались).
python3 tyre_game.py <папка v2> [тест] — заменяет грани резины (материал g2) в wheel_front / outer / inner"""
import sys, json, struct, math, os, time
sys.path.insert(0, '/home/user/my-project/tools/blender')
import numpy as np, bpy, bmesh
import hd785_wheel as W, mlib
V2 = sys.argv[1]; T0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
coll = bpy.data.collections.new("t"); bpy.context.scene.collection.children.link(coll); mat = bpy.data.materials.new("r")
class MM(dict):
    def __missing__(s, k): return mat
OB = []
W.join = lambda c, n, o: (OB.extend(o), o[0])[1]; W._mark = lambda *a, **k: None
W._tire(coll, MM(), W.R_TIRE, W.W_TIRE)
print("собрано", len(OB), [(o.name, len(o.data.polygons)) for o in OB[:12]], round(time.time() - T0, 1), "с", flush=True)
def mesh_arrays(me):
    me.calc_loop_triangles(); n = len(me.loop_triangles); v = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
    tl = np.empty(n * 3, 'i4'); me.loop_triangles.foreach_get('loops', tl); lv = np.empty(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', lv); cn = np.empty(len(me.loops) * 3, 'f4'); me.corner_normals.foreach_get('vector', cn)
    return v[lv[tl]], cn.reshape(-1, 3)[tl]
def finish(o, target, ang, wn=True, dissolve=None):
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-5)
    if dissolve: bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(dissolve), verts=bm.verts[:], edges=bm.edges[:], delimit=set())
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); n0 = len(bm.faces); bm.to_mesh(me); bm.free(); p = bpy.data.objects.new("p", me); coll.objects.link(p)
    if target and n0 > target: d = p.modifiers.new("d", 'DECIMATE'); d.ratio = target / n0; d.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get(); m2 = bpy.data.meshes.new_from_object(p.evaluated_get(dg)); m2.shade_smooth(); m2.set_sharp_from_angle(angle=math.radians(ang)); q = bpy.data.objects.new("q", m2); coll.objects.link(q)
    if wn: w = q.modifiers.new("w", 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.mode = 'FACE_AREA'; w.weight = 80
    dg = bpy.context.evaluated_depsgraph_get(); m3 = bpy.data.meshes.new_from_object(q.evaluated_get(dg)); r = mesh_arrays(m3); print("  ", o.name, n0, "→", len(r[0]), flush=True); return r
# боковина: профиль из 161 точки, прореженный до отклонения 0,3 мм; нормали — по самому профилю
def rdp(P, e):
    a, b = P[0], P[-1]; d = b - a; L = np.hypot(*d); D = np.abs(d[0] * (P[:, 1] - a[1]) - d[1] * (P[:, 0] - a[0])) / max(L, 1e-9); i = int(D.argmax())
    return np.array([a, b]) if D[i] < e or len(P) < 3 else np.vstack([rdp(P[:i + 1], e)[:-1], rdp(P[i:], e)])
body = OB[0]; co = np.array([v.co[:] for v in body.data.vertices]); rr = np.hypot(co[:, 1], co[:, 2]); a = np.arctan2(-co[:, 1], co[:, 2]); s0 = a[0]; k = np.abs(np.angle(np.exp(1j * (a - s0)))) < 1e-3
P = np.stack([rr[k], co[k, 0]], 1); half = P.shape[0] // 2; P = np.vstack([rdp(P[:half + 1], 3e-4)[:-1], rdp(P[half:], 3e-4)]); print("профиль", P.shape[0], "точек, r", P[:, 0].min().round(3), P[:, 0].max().round(3))
seg = np.diff(P, axis=0); nn = np.stack([-seg[:, 1], seg[:, 0]], 1); nn /= np.linalg.norm(nn, axis=1)[:, None]      # нормаль отрезка (r, x)
if (nn[len(nn) // 2, 0]) < 0: nn = -nn
N = 96; TR, TN = [], []
def pn(i, side):      # нормаль в точке профиля: общая, если излом < 40°
    A, B = (nn[i - 1] if i > 0 else nn[0]), (nn[i] if i < len(nn) else nn[-1])
    if A @ B > 0.766: m = A * np.linalg.norm(seg[i - 1] if i > 0 else seg[0]) ** -1 + B * np.linalg.norm(seg[i] if i < len(nn) else seg[-1]) ** -1; return m / np.linalg.norm(m)
    return A if side else B
def pt(r, x, t): return np.array([x, -r * math.sin(t), r * math.cos(t)])
for i in range(len(P) - 1):
    n0, n1 = pn(i, False), pn(i + 1, True)
    for j in range(N):
        t0, t1 = 2 * math.pi * j / N, 2 * math.pi * (j + 1) / N; q = [pt(*P[i], t0), pt(*P[i + 1], t0), pt(*P[i + 1], t1), pt(*P[i], t1)]; m = [pt(n0[0], n0[1], t0), pt(n1[0], n1[1], t0), pt(n1[0], n1[1], t1), pt(n0[0], n0[1], t1)]
        for f in ((0, 1, 2), (0, 2, 3)): TR.append([q[z] for z in f]); TN.append([m[z] for z in f])
parts = [(np.array(TR, 'f4'), np.array(TN, 'f4'))]
band = [o for o in OB if o.name.startswith("wheel_tread")]; let = [o for o in OB[1:] if o not in band]
for o in band: parts.append(finish(o, 30000, 38, True, 1.0))
tot = sum(len(o.data.polygons) for o in let) or 1; nl = {}
for o in let: parts.append(finish(o, max(160, int((len(o.data.polygons) if o.type == 'MESH' else 600) * min(1.0, 16000 / tot))), 45, True))
V = np.vstack([p[0].reshape(-1, 3) for p in parts]); Nn = np.vstack([p[1].reshape(-1, 3) for p in parts])
G = lambda q: np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1)      # Blender → Godot
V, Nn = G(V), G(Nn)
fn = np.cross(V[1::3] - V[0::3], V[2::3] - V[0::3]); bad = (fn * (Nn[0::3] + Nn[1::3] + Nn[2::3])).sum(1) < 0; I = np.arange(len(V)).reshape(-1, 3); I[bad] = I[bad][:, [0, 2, 1]]; area = np.linalg.norm(fn, axis=1); I = I[area > 1e-10]; print("перевёрнуто", int(bad.sum()), "граней", len(I))
key = np.hstack([np.round(V / 1e-5), np.round(Nn * 100)]).astype('i8'); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); V, Nn = V[first].astype('f4'), Nn[first].astype('f4'); Nn /= np.linalg.norm(Nn, axis=1)[:, None]; I = inv[I].astype('u4'); print("вершин", len(V), "граней", len(I), "рамка", V.min(0).round(3), V.max(0).round(3))
def acc(J, B, i):
    a_ = J['accessors'][i]; v = J['bufferViews'][a_['bufferView']]; o = v.get('byteOffset', 0) + a_.get('byteOffset', 0); t = {5123: '<u2', 5125: '<u4', 5126: '<f4', 5121: 'u1', 5120: 'i1', 5122: '<i2'}[a_['componentType']]; c = {'SCALAR': 1, 'VEC3': 3}[a_['type']]; w = np.dtype(t).itemsize * c; st = v.get('byteStride', 0) or w
    return np.ndarray((a_['count'], c), t, bytes(B), o, (st, np.dtype(t).itemsize)).copy()
from scipy.spatial import cKDTree
for nm in ("front", "outer", "inner"):
    f = "%s/hd785_v2_wheel_%s.glb" % (V2, nm); b = open(f, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); B = bytearray(b[28 + n:]); mats = [m['name'] for m in J['materials']]
    pr = [p for p in J['meshes'][0]['primitives'] if mats[p['material']] == 'g2'][0]; P0 = acc(J, B, pr['attributes']['POSITION']).astype('f8'); r0 = np.hypot(P0[:, 1], P0[:, 2]); d, _ = cKDTree(V).query(P0[::7]); print(nm, "старая рамка", P0.min(0).round(3), P0.max(0).round(3), "r мин", r0.min().round(3), "граней", len(acc(J, B, pr['indices'])) // 3, "до новой: медиана %.4f, 99%% %.4f" % (np.median(d), np.percentile(d, 99)))
    I0 = acc(J, B, pr['indices']).astype('i8').reshape(-1, 3); N0 = acc(J, B, pr['attributes']['NORMAL']); keep = I0[(r0[I0] < 0.69).all(1)]; u, iv = np.unique(keep, return_inverse=True); print("   не шина, оставлено граней", len(keep), "r", (r0[u].min().round(3), r0[u].max().round(3)) if len(u) else "")
    N0 = N0.astype('f4') / {5120: 127.0, 5122: 32767.0}.get(J['accessors'][pr['attributes']['NORMAL']]['componentType'], 1.0); Vq = np.vstack([V, P0[u].astype('f4')]).astype('f4'); Nq = np.vstack([Nn, N0[u]]).astype('f4'); Iq = np.vstack([I, iv.reshape(-1, 3) + len(V)]).astype('u4')
    if len(sys.argv) > 2: continue
    def put(arr, tgt):
        while len(B) % 4: B.append(0)
        J['bufferViews'].append({"buffer": 0, "byteOffset": len(B), "byteLength": arr.nbytes, "target": tgt}); B.extend(arr.tobytes()); return len(J['bufferViews']) - 1
    def ac(arr, ct, ty, tgt, mm=False):
        e = {"bufferView": put(arr, tgt), "componentType": ct, "count": len(arr) if ty != "SCALAR" else arr.size, "type": ty}
        if mm: e["min"] = [float(x) for x in arr.min(0)]; e["max"] = [float(x) for x in arr.max(0)]
        J['accessors'].append(e); return len(J['accessors']) - 1
    pr['attributes'] = {"POSITION": ac(Vq, 5126, "VEC3", 34962, True), "NORMAL": ac(Nq, 5126, "VEC3", 34962)}; pr['indices'] = ac(Iq.reshape(-1), 5125, "SCALAR", 34963)
    J['buffers'][0]['byteLength'] = len(B); js = json.dumps(J, ensure_ascii=False).encode(); js += b' ' * (-len(js) % 4); B += b'\0' * (-len(B) % 4)
    out = struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(B)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(B), b'BIN\0') + bytes(B); open(f + ".tmp", 'wb').write(out); os.replace(f + ".tmp", f)
print("всего", round(time.time() - T0, 1), "с")
