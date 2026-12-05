"""Основа тела фигуры: базовая сетка MakeHuman, женский морф, полнее (обратный морф «минимальный вес»), поза — руки вдоль тела."""
import bpy, sys, os, json, numpy as np
from mathutils import Vector
S = "/tmp/claude-0/s/704453742176/scratchpad/"
sys.path.insert(0, "/home/user/my-project/tools/blender")
import body as B, body_mh as BM
BM.MH = "/tmp/claude-0/s/704453742176/scratchpad/mhT"
WGT = float(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else 0.45
bpy.ops.wm.read_factory_settings(use_empty=True); B.make_materials()
V, VT, F = BM.load_obj()
for nm, w in (("asian-female-young", 0.5), ("caucasian-female-young", 0.5), ("universal-female-young-averagemuscle-maxweight", WGT)):
    for i, d in BM.load_target(nm).items():
        V[i][0] += d[0] * w; V[i][1] += d[1] * w; V[i][2] += d[2] * w
P = [Vector((x * 0.1, -z * 0.1, y * 0.1)) for x, y, z in V]
groups = {}
for g, cs in F:
    s = groups.setdefault(g, set())
    for vi, _ in cs: s.add(vi)
ground = min(P[i].z for i in groups["body"])
eye = sum((P[i] for i in groups["joint-l-eye"]), Vector()) / len(groups["joint-l-eye"])
k = BM.EYE / (eye.z - ground)
P = [Vector((p.x * k, p.y * k, (p.z - ground) * k)) for p in P]
J = {g[6:]: sum((P[i] for i in ids), Vector()) / len(ids) for g, ids in groups.items() if g.startswith("joint-")}
print("k", k, "eyes", J["l-eye"], J["r-eye"], "head", J["head"], "neck", J["neck"])
rig = BM.build_rig(J, True); ao = BM.make_armature(rig); W = BM.game_weights()
body = BM.make_obj("mh_body", P, VT, F, {"body"}, W, rig, ao)
tights = BM.make_obj("mh_tights", P, VT, F, {"helper-tights"}, W, rig, ao, uv=False)
BM.to_game_rest(ao, [body, tights], True)
bpy.data.objects.remove(tights)
co = np.array([v.co for v in body.data.vertices])
print("verts", len(co), "min", co.min(0).round(3), "max", co.max(0).round(3))
hz = co[:, 2] > J["head"].z
print("head box", co[hz].min(0).round(3), co[hz].max(0).round(3))
body["eyeL"] = list(J["l-eye"]); body["eyeR"] = list(J["r-eye"]); body["headJ"] = list(J["head"]); body["neckJ"] = list(J["neck"])
json.dump({k_: list(v) for k_, v in J.items()}, open(S + "nw/J.json", "w"))
bpy.ops.wm.save_as_mainfile(filepath=S + "nw/body0.blend")
