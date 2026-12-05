import bpy, json, numpy as np
from mathutils import Vector as V
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="/home/user/my-project/game/assets/heads/head_a.glb")
face = bpy.data.objects["face"]
me = face.data
vs = np.array([(face.matrix_world @ v.co).to_tuple() for v in me.vertices])
print("nverts", len(vs))
lm = np.array(json.load(open("landmarks.json"))["head_a"]["lm"])
# fit similarity-free: check if mesh idx order matches landmarks via pairwise distance correlation
idx = [1, 2, 33, 263, 98, 327, 168, 6, 13, 14, 61, 291, 152, 10]
D_m = np.array([[np.linalg.norm(vs[a]-vs[b]) for b in idx] for a in idx])
D_l = np.array([[np.linalg.norm(lm[a]-lm[b]) for b in idx] for a in idx])
print("corr pairwise", np.corrcoef(D_m.ravel(), D_l.ravel())[0,1])
for i in idx: print(i, "mesh", np.round(vs[i],4))
np.save("mesh_face_verts.npy", vs)
