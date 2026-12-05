import bpy, numpy as np, json
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + "figure_head_best.blend")
face = bpy.data.objects["face"]; me = face.data; uv = me.uv_layers.active.data
img = bpy.data.images["head_a_photo"]; W, H = img.size
vpos = np.array([(face.matrix_world @ v.co)[:] for v in me.vertices])
vuv = np.zeros((len(me.vertices), 2))
for l in me.loops: vuv[l.vertex_index] = uv[l.index].uv
vpx = np.stack([vuv[:, 0] * (W - 1), (1 - vuv[:, 1]) * (H - 1)], 1)
G = json.load(open(S + "np/g_pts.json"))
lm = np.array(G["lm"]); print("tex", W, H, "g", G["w"], G["h"])
front = vpos[:, 1] < -0.06
res = {}
for i in [1, 2, 98, 327, 129, 358, 6, 168, 195, 197, 5, 4, 19, 94, 97, 326]:
    d = np.linalg.norm(vpx - lm[i], axis=1); d[~front] = 1e9
    k = np.argsort(d)[:4]
    p = vpos[k].mean(0); res[i] = p.tolist()
    print(i, "uvdist %.1f px" % d[k].mean(), "mesh x %.4f y %.4f z %.4f" % tuple(p))
json.dump(res, open(S + "np/corr.json", "w"))
