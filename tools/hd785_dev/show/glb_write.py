"""Прямая запись GLB из деталей Blender: write(objs, org, path, name) — одна сетка, поверхность на каждый материал, оси glTF (x, z, −y).
Зачем: join + экспортёр Blender — 50 мс на деталь, шасси из 8000 деталей шло 7 минут; здесь — секунды (24.12.2026)."""
import json
import struct
import bpy
import math
import numpy as np


def _mat(m):
    """Материал glTF по Principled BSDF: цвет, металличность, шероховатость; картинка — если она подключена к цвету."""
    if m is None:
        return {"name": "-", "pbrMetallicRoughness": {"baseColorFactor": [.5, .5, .5, 1], "metallicFactor": 0, "roughnessFactor": .6}}, None
    n = next((x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None) if m.node_tree else None; img = None
    if n is None:
        c, r, k = tuple(m.diffuse_color), m.roughness, m.metallic; print("  нет Principled:", m.name)
    else:
        c, r, k = tuple(n.inputs["Base Color"].default_value), n.inputs["Roughness"].default_value, n.inputs["Metallic"].default_value; L = n.inputs["Base Color"].links
        if L and L[0].from_node.type == "TEX_IMAGE": img = L[0].from_node.image
        elif L: print("  цвет материала задан узлами, взят цвет по умолчанию:", m.name, [round(x, 3) for x in c[:3]])
    d = {"name": m.name, "pbrMetallicRoughness": {"baseColorFactor": [float(x) for x in c[:3]] + [1.0], "metallicFactor": float(k), "roughnessFactor": float(r)}}
    e = n.inputs["Emission Color"].default_value if n else None; es = n.inputs["Emission Strength"].default_value if n else 0
    if es > 0: d["emissiveFactor"] = [min(1.0, float(x) * es) for x in e[:3]]
    if img: d["pbrMetallicRoughness"]["baseColorFactor"] = [1, 1, 1, 1]
    return d, img


def _key(m, cache={}):
    """Одинаковые материалы (копии .001, .002) — одна поверхность: ключ по цвету, блеску, картинке и роли (стекло)."""
    k = m.name if m else "-"
    if k not in cache:
        d, img = _mat(m); r = d["pbrMetallicRoughness"]; q = "glass" if "glass" in k.lower() else ""
        cache[k] = q + str([round(x, 3) for x in r["baseColorFactor"]] + [round(r["metallicFactor"], 2), round(r["roughnessFactor"], 2), d.get("emissiveFactor"), img.name if img else None])
    return cache[k]


def _facet_normals(V, T, C, L, deg=40.0):
    """Нормали углов с весом по площади граней в пределах 40°: после упрощения у края плоского листа усреднялись нормали листа и отгиба,
    и на листе появлялись ложные складки (замечание заказчика 24.12.2026, поддон двигателя и баки снизу)."""
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); u = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15); _, vid = np.unique(np.round(V * 20000).astype(np.int64) @ np.array((1, 2 ** 21, 2 ** 42)), return_inverse=True)
    w = np.linalg.norm(n, axis=1) / np.maximum(np.max([np.linalg.norm(V[T[:, (k + 1) % 3]] - V[T[:, k]], axis=1) for k in range(3)], axis=0), 1e-9)      # ширина грани, м
    c = vid.ravel()[T].ravel(); f = np.repeat(np.arange(len(T)), 3); o = np.argsort(c, kind="stable"); g = c[o]; st = np.flatnonzero(np.r_[True, g[1:] != g[:-1]]); d = np.diff(np.r_[st, len(g)]); D = np.repeat(d, d); S0 = np.repeat(st, d); W = np.zeros((len(o), 3)); lim = math.cos(math.radians(deg)); i0 = 0; cs = np.cumsum(D)
    while i0 < len(o):                                                                         # порциями: пары «угол — соседняя грань той же вершины»
        i1 = max(i0 + 1, int(np.searchsorted(cs, (cs[i0 - 1] if i0 else 0) + 4000000))); q = np.arange(i0, i1); A = np.repeat(q, D[q]); k = np.arange(len(A)) - np.repeat(np.cumsum(D[q]) - D[q], D[q]); B = S0[A] + k; fa, fb = f[o[A]], f[o[B]]; cs2 = np.einsum("ij,ij->i", u[fa], u[fb]); ok = (cs2 > lim) & ~((w[fa] > 0.1) & (w[fb] > 0.1) & (cs2 < 0.990))      # два широких листа под углом > 8° — острый гиб, а не скругление
        for ax in range(3): W[:, ax] += np.bincount(A[ok], n[fb[ok], ax], len(o))
        i0 = i1
    R = np.empty_like(W); R[o] = W; l = np.linalg.norm(R, axis=1, keepdims=True); R = np.where(l > 1e-15, R / np.maximum(l, 1e-15), C[L]); C = C.copy(); sg = np.sign(np.einsum("ij,ij->i", R, C[L])); C[L] = R * np.where(sg < 0, -1, 1)[:, None]      # вывернутые детали остаются как были
    return C


def write(objs, org, path, name):
    S = {}
    for o in objs:
        me = o.data; me.calc_loop_triangles(); k = len(me.loop_triangles)
        if not k: continue
        M = np.array(org @ o.matrix_world, np.float64); N = np.linalg.inv(M[:3, :3]).T; V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        C = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", C); C = C.reshape(-1, 3) @ N.T; C /= np.maximum(np.linalg.norm(C, axis=1, keepdims=True), 1e-12)
        L = np.empty(k * 3, np.int32); me.loop_triangles.foreach_get("loops", L); T = np.empty(k * 3, np.int32); me.loop_triangles.foreach_get("vertices", T); mi = np.empty(k, np.int32); me.loop_triangles.foreach_get("material_index", mi)
        if np.linalg.det(M[:3, :3]) < 0: L = L.reshape(-1, 3)[:, ::-1].reshape(-1); T = T.reshape(-1, 3)[:, ::-1].reshape(-1); C = C                       # зеркальная деталь: обход граней наоборот (нормаль уже верная)
        C = _facet_normals(V, T.reshape(-1, 3), C, L)
        U = None
        if me.uv_layers.active: U = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", U); U = U.reshape(-1, 2) * (1, -1) + (0, 1)
        for m in np.unique(mi):
            q = np.repeat(mi == m, 3); mt = me.materials[min(m, len(me.materials) - 1)] if me.materials else None; P = V[T[q]]; W = C[L[q]]
            s = S.setdefault(_key(mt), [mt, [], [], []]); s[1].append(P); s[2].append(W); s[3].append(U[L[q]] if U is not None else np.zeros((len(P), 2)))
    J = {"asset": {"version": "2.0"}, "extensionsUsed": ["KHR_mesh_quantization"], "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"name": name, "mesh": 0}], "materials": [], "accessors": [], "bufferViews": [], "meshes": [{"name": name, "primitives": []}]}; B = bytearray(); nt = 0

    def view(a, tgt=None, stride=0):
        while len(B) % 4: B.append(0)
        J["bufferViews"].append({"buffer": 0, "byteOffset": len(B), "byteLength": len(a), **({"target": tgt} if tgt else {}), **({"byteStride": stride} if stride else {})}); B.extend(a); return len(J["bufferViews"]) - 1

    def acc(a, t, ct, tgt, mm=False, stride=0):
        J["accessors"].append({"bufferView": view(a.tobytes(), tgt, stride), **({"normalized": True} if stride else {}), "componentType": ct, "count": len(a), "type": t, **({"min": a.min(0).tolist(), "max": a.max(0).tolist()} if mm else {})}); return len(J["accessors"]) - 1
    for nm in sorted(S):
        mt, P, W, U = S[nm]; P, W, U = (np.concatenate(x).astype(np.float32) for x in (P, W, U)); P = P[:, [0, 2, 1]] * np.float32((1, 1, -1)); W = W[:, [0, 2, 1]] * np.float32((1, 1, -1)); d, img = _mat(mt)
        K = np.concatenate([np.round(P * 20000).astype(np.int32), np.round(W * 200).astype(np.int32)] + ([np.round(U * 8192).astype(np.int32)] if img else []), 1); K = np.ascontiguousarray(K)
        _, i, inv = np.unique(K.view(np.dtype((np.void, K.dtype.itemsize * K.shape[1]))).ravel(), return_index=True, return_inverse=True); I = inv.astype(np.uint32).reshape(-1, 3)
        I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]; nt += len(I); at = {"POSITION": acc(P[i], "VEC3", 5126, 34962, True), "NORMAL": acc(np.pad(np.round(W[i] * 127).astype(np.int8), ((0, 0), (0, 1))), "VEC3", 5120, 34962, stride=4)}
        if img:
            at["TEXCOORD_0"] = acc(U[i], "VEC2", 5126, 34962); raw = bytes(img.packed_file.data) if img.packed_file else open(bpy.path.abspath(img.filepath), "rb").read()
            J.setdefault("images", []).append({"bufferView": view(raw), "mimeType": "image/png" if raw[:4] == b"\x89PNG" else "image/jpeg", "name": img.name}); J.setdefault("textures", []).append({"source": len(J["images"]) - 1}); d["pbrMetallicRoughness"]["baseColorTexture"] = {"index": len(J["textures"]) - 1}
        J["materials"].append(d); J["meshes"][0]["primitives"].append({"attributes": at, "indices": acc(I.reshape(-1), "SCALAR", 5125, 34963), "material": len(J["materials"]) - 1})
    while len(B) % 4: B.append(0)
    J["buffers"] = [{"byteLength": len(B)}]; js = json.dumps(J, ensure_ascii=False).encode(); js += b" " * (-len(js) % 4)
    with open(path, "wb") as f: f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(B)) + struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(B), b"BIN\0")); f.write(B)
    return nt, len(S)
