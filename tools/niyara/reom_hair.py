"""Причёска: готовое каре MakeHuman «Bob Curled Under» (автор MRT, CC0) → посадка на голову модели по размерам черепа,
затем выталкивание из головы (зазор ≥ 3 мм, проверка числом). python reom_hair.py -- src.blend dst.blend"""
import bpy, bmesh, sys, os, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
S = "/tmp/claude-0/s/704453742176/scratchpad/"
sys.path.insert(0, "/home/user/my-project/tools/blender")
import body_mh as BM, casual_mh as CM
BM.MH = S + "mhT"
a = sys.argv[sys.argv.index("--") + 1:]
HD = S + "hairpk/h1/hair/toigo_curled_under_bob/"
# --- голова MakeHuman (женский морф) и причёска на ней
V, VT, F = BM.load_obj()
for nm, w in (("asian-female-young", 0.5), ("caucasian-female-young", 0.5)):
    for i, d in BM.load_target(nm).items(): V[i][0] += d[0] * w; V[i][1] += d[1] * w; V[i][2] += d[2] * w
P = [Vector((x * 0.1, -z * 0.1, y * 0.1)) for x, y, z in V]
groups = {}
for g, cs in F:
    s_ = groups.setdefault(g, set())
    for vi, _ in cs: s_.add(vi)
eyeM = sum((P[i] for g in ("joint-l-eye", "joint-r-eye") for i in groups[g]), Vector()) / (len(groups["joint-l-eye"]) + len(groups["joint-r-eye"]))
obj, sc, refs, dels = CM.read_mhclo(HD + "toigo_curled_under_bob.mhclo")
nv, vts, faces = CM.load_obj_faces(HD + obj)
HP = np.array([p[:] for p in CM.fit(refs, sc, P)])
MB = np.array([P[i][:] for i in groups["body"]])
def dims(pts, eye):
    up = pts[pts[:, 2] > eye[2] + 0.03]; band = pts[(pts[:, 2] > eye[2] + 0.03) & (pts[:, 2] < eye[2] + 0.07)]
    hd = pts[pts[:, 2] > eye[2] - 0.02]
    return {"hw": float(np.abs(up[:, 0]).max()), "top": float(pts[:, 2].max()), "back": float(hd[:, 1].max()), "front": float(band[:, 1].min()), "ez": float(eye[2])}
dm = dims(MB[MB[:, 2] > eyeM.z - 0.12], np.array(eyeM))
# --- голова модели
bpy.ops.wm.open_mainfile(filepath=a[0])
o = bpy.data.objects["cm_reom"]; me = o.data
dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).to_mesh()
co = np.array([v.co[:] for v in ev.vertices]); pm = np.array([p.material_index for p in ev.polygons]); polys = [p.vertices[:] for p in ev.polygons]
eyev = np.unique(np.concatenate([np.array(p) for p, m in zip(polys, pm) if m <= 2])); eyeR = co[eyev].mean(0)
skin = np.unique(np.concatenate([np.array(p) for p, m in zip(polys, pm) if m == 3]))
dr = dims(co[skin][co[skin][:, 2] > eyeR[2] - 0.12], eyeR)
print("голова MakeHuman", {k: round(v, 4) for k, v in dm.items()}); print("голова модели   ", {k: round(v, 4) for k, v in dr.items()})
K = float(os.environ.get("HAIR_K", 1.0))
X = HP.copy()
X[:, 0] = HP[:, 0] * dr["hw"] / dm["hw"] * K
X[:, 2] = dr["ez"] + (HP[:, 2] - dm["ez"]) * (dr["top"] - dr["ez"]) / (dm["top"] - dm["ez"])
X[:, 1] = dr["front"] + (HP[:, 1] - dm["front"]) * (dr["back"] - dr["front"]) / (dm["back"] - dm["front"])
# --- выталкивание из головы и плеч: зазор не меньше GAP
GAP = 0.003
sf = [p for p, m in zip(polys, pm) if m >= 3]
bvh = BVHTree.FromPolygons(co.tolist(), sf)
def clear(X):
    n_in = 0; dmin = 1e9
    for i in range(len(X)):
        loc, nrm, _, dist = bvh.find_nearest(Vector(X[i]))
        sd = (Vector(X[i]) - loc).dot(nrm)
        dmin = min(dmin, sd)
        if sd < GAP: X[i] = np.array(loc + nrm * GAP); n_in += 1
    return n_in, dmin
for it in range(3):
    n_in, dmin = clear(X); print("проход %d: поправлено вершин %d, минимальный зазор до поправки %.1f мм" % (it, n_in, dmin * 1e3))
n_in, dmin = clear(X.copy()); print("КОНТРОЛЬ волосы–голова: вершин ближе %.0f мм: %d, минимальный зазор %.2f мм" % (GAP * 1e3, n_in, dmin * 1e3))
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify(); bv = [bm.verts.new(p) for p in X]
for fc in faces:
    try: f = bm.faces.new([bv[i] for i, _ in fc])
    except ValueError: continue
    f.smooth = True
    for lp, (_, ti) in zip(f.loops, fc):
        if ti >= 0: lp[uvl].uv = vts[ti]
hm = bpy.data.meshes.new("hair"); bm.to_mesh(hm); bm.free()
ho = bpy.data.objects.new("hair", hm); bpy.context.scene.collection.objects.link(ho)
sub = ho.modifiers.new("sub", "SUBSURF"); sub.levels = 2; sub.render_levels = 2
# --- материал: рисунок прядей из текстуры причёски, цвет — тёмный, как на изображении
m = bpy.data.materials.new("ny_hair"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(HD + "GingerHair.png")
bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(tx.outputs[0], bw.inputs[0])
rmp = nt.nodes.new("ShaderNodeMapRange"); rmp.inputs[1].default_value = 0.05; rmp.inputs[2].default_value = 0.8; rmp.inputs[3].default_value = 0.35; rmp.inputs[4].default_value = 1.6; nt.links.new(bw.outputs[0], rmp.inputs[0])
mul = nt.nodes.new("ShaderNodeMixRGB"); mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1; mul.inputs[1].default_value = (0.022, 0.016, 0.013, 1); nt.links.new(rmp.outputs[0], mul.inputs[2])
nt.links.new(mul.outputs[0], b.inputs["Base Color"]); nt.links.new(tx.outputs["Alpha"], b.inputs["Alpha"])
nm = nt.nodes.new("ShaderNodeTexImage"); nm.image = bpy.data.images.load(HD + "BakedHairNORMAL.png"); nm.image.colorspace_settings.name = "Non-Color"
nmap = nt.nodes.new("ShaderNodeNormalMap"); nmap.inputs[0].default_value = 0.8; nt.links.new(nm.outputs[0], nmap.inputs[1]); nt.links.new(nmap.outputs[0], b.inputs["Normal"])
b.inputs["Roughness"].default_value = 0.38; b.inputs["Specular IOR Level"].default_value = 0.6
try: b.inputs["Anisotropic"].default_value = 0.6
except Exception: pass
hm.materials.append(m)
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=a[1])
