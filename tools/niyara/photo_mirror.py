"""Где кожа на фото закрыта волосами (её левая щека и висок), цвет берётся с фото зеркально — с симметричной точки другой
стороны лица (UV «photomirror», вес pwm = pw зеркальной точки × (1 − pw)), с той же поправкой света pcorr.
python photo_mirror.py -- in.blend out.blend"""
import bpy, sys, os, numpy as np
from mathutils.kdtree import KDTree
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data; N = len(me.vertices)
C = np.array([v.co[:] for v in me.vertices]); pw = np.zeros(N, np.float32); me.attributes["pw"].data.foreach_get("value", pw)
pc = np.zeros(N * 4, np.float32); me.color_attributes["pcorr"].data.foreach_get("color", pc); pc = pc.reshape(-1, 4)
kd = KDTree(N)
for i, p in enumerate(C): kd.insert(p, i)
kd.balance()
mir = np.array([kd.find((-p[0], p[1], p[2]))[1] for p in C]); dmi = np.array([kd.find((-p[0], p[1], p[2]))[2] for p in C])
pwm = pw[mir] * (1 - pw) * (dmi < 0.004) * (C[:, 2] > 1.5)
uvP = me.uv_layers["photoproj"].data; vuv = np.zeros((N, 2))
for l in me.loops: vuv[l.vertex_index] = uvP[l.index].uv
# бровь: её левая (x > 0) целиком зеркально с правой — на фото хвост левой закрыт прядью
import json, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); ph = Image.open(S + "nw/photo.jpg"); PW, PH = ph.size
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=S + "dl/face_landmarker.task"), num_faces=1))
r_ = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(ph.convert("RGB"))))); Lp = np.array([[q.x * PW, q.y * PH] for q in r_.face_landmarks[0]])
BR = [70, 63, 105, 66, 107, 55, 65, 52, 53, 46]                    # её правая бровь (на фото слева)
uvv = np.c_[vuv[:, 0] * PW, (1 - vuv[:, 1]) * PH]
def dseg(P, Q):
    d = np.full(len(P), 1e9)
    for k in range(len(Q)): d = np.minimum(d, np.linalg.norm(P - Q[k], axis=1))
    return d
s_ = 0.5 * (np.linalg.norm(A_[:3, 0]) + np.linalg.norm(A_[:3, 1]))
right_brow = (C[:, 0] < 0) & (dseg(uvv, Lp[BR]) < float(os.environ.get("BRPX", 0.012)) * s_)
bw = np.zeros(N); bw[mir[right_brow]] = 1.0                        # зеркальные точки на её левой стороне
adj = [[] for _ in range(N)]
for e in me.edges: i, j = e.vertices; adj[i].append(j); adj[j].append(i)
for _ in range(int(os.environ.get("BRS", 4))): bw = np.array([0.5 * bw[i] + 0.5 * (bw[adj[i]].mean() if adj[i] else bw[i]) for i in range(N)])
bw = np.clip(bw * 1.6, 0, 1) * (C[:, 0] > 0.004)
pwm = bw if os.environ.get("BROWONLY", "1") == "1" else np.maximum(pwm, bw); pw2 = pw * (1 - bw)
me.attributes["pw"].data.foreach_set("value", pw2.astype(np.float32))
print("бровь: зеркально вершин %d" % int((bw > 0.5).sum()))
if "photomirror" in me.uv_layers: me.uv_layers.remove(me.uv_layers["photomirror"])
um = me.uv_layers.new(name="photomirror"); lv = np.array([l.vertex_index for l in me.loops]); um.data.foreach_set("uv", vuv[mir][lv].astype(np.float32).ravel())
for nm, val in (("pwm", pwm),):
    if nm in me.attributes: me.attributes.remove(me.attributes[nm])
    at = me.attributes.new(nm, 'FLOAT', 'POINT'); at.data.foreach_set("value", val.astype(np.float32))
if "pcorrm" in me.color_attributes: me.color_attributes.remove(me.color_attributes["pcorrm"])
ca = me.color_attributes.new("pcorrm", 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set("color", pc[mir].astype(np.float32).ravel())
print("зеркально с фото: вершин %d (вес > 0,5)" % int((pwm > 0.5).sum()))
nt = bpy.data.materials["ny_face"].node_tree; n = nt.nodes; L = nt.links; pm = n["photo_mix"]; g = n["Mix (Legacy).003"]
src_old = pm.inputs["Color1"].links[0].from_socket
phimg = [x.image for x in n if x.type == 'TEX_IMAGE' and x.image and x.image.name.startswith("photo")][0]
uvn = n.new("ShaderNodeUVMap"); uvn.uv_map = "photomirror"; tx = n.new("ShaderNodeTexImage"); tx.image = phimg; tx.extension = 'CLIP'; tx.interpolation = 'Cubic'; L.new(uvn.outputs["UV"], tx.inputs["Vector"])
g2 = n.new("ShaderNodeMixRGB"); g2.blend_type = 'MULTIPLY'; g2.inputs["Fac"].default_value = 1; g2.inputs["Color2"].default_value = g.inputs["Color2"].default_value; L.new(tx.outputs["Color"], g2.inputs["Color1"])
at = n.new("ShaderNodeAttribute"); at.attribute_name = "pcorrm"; m2 = n.new("ShaderNodeMixRGB"); m2.blend_type = 'MULTIPLY'; m2.inputs["Fac"].default_value = 1
L.new(g2.outputs["Color"], m2.inputs["Color1"]); L.new(at.outputs["Color"], m2.inputs["Color2"])
m3 = n.new("ShaderNodeMixRGB"); m3.blend_type = 'MULTIPLY'; m3.inputs["Fac"].default_value = 1; m3.inputs["Color2"].default_value = (2, 2, 2, 1); L.new(m2.outputs["Color"], m3.inputs["Color1"])
aw = n.new("ShaderNodeAttribute"); aw.attribute_name = "pwm"; mx = n.new("ShaderNodeMixRGB"); mx.name = "mirror_mix"
L.new(aw.outputs["Fac"], mx.inputs["Fac"]); L.new(src_old, mx.inputs["Color1"]); L.new(m3.outputs["Color"], mx.inputs["Color2"]); L.new(mx.outputs["Color"], pm.inputs["Color1"])
bpy.ops.wm.save_as_mainfile(filepath=a[1])
