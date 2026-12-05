import bpy, numpy as np, json
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + "figure_head_best.blend")
face = bpy.data.objects["face"]; me = face.data; uv = me.uv_layers.active.data
W, H = bpy.data.images["head_a_photo"].size
mw = face.matrix_world
vpos = np.array([(mw @ v.co)[:] for v in me.vertices])
Xb = np.full((H, W), np.nan, np.float32); Zb = Xb.copy(); Yb = Xb.copy()
for tri in me.loop_triangles:
    vi = list(tri.vertices); p = vpos[vi]
    if p[:, 1].mean() > -0.03: continue
    q = np.array([[uv[l].uv[0] * (W - 1), (1 - uv[l].uv[1]) * (H - 1)] for l in tri.loops])
    x0, x1 = int(np.floor(q[:, 0].min())), int(np.ceil(q[:, 0].max())); y0, y1 = int(np.floor(q[:, 1].min())), int(np.ceil(q[:, 1].max()))
    xs, ys = np.meshgrid(np.arange(max(x0, 0), min(x1, W - 1) + 1), np.arange(max(y0, 0), min(y1, H - 1) + 1))
    den = (q[1, 1] - q[2, 1]) * (q[0, 0] - q[2, 0]) + (q[2, 0] - q[1, 0]) * (q[0, 1] - q[2, 1])
    if abs(den) < 1e-9: continue
    a = ((q[1, 1] - q[2, 1]) * (xs - q[2, 0]) + (q[2, 0] - q[1, 0]) * (ys - q[2, 1])) / den
    b = ((q[2, 1] - q[0, 1]) * (xs - q[2, 0]) + (q[0, 0] - q[2, 0]) * (ys - q[2, 1])) / den
    c = 1 - a - b; ins = (a >= -0.02) & (b >= -0.02) & (c >= -0.02)
    for buf, k in ((Xb, 0), (Yb, 1), (Zb, 2)):
        buf[ys[ins], xs[ins]] = (a * p[0, k] + b * p[1, k] + c * p[2, k])[ins]
np.savez(S + "np/face_buf.npz", X=Xb, Y=Yb, Z=Zb)
# landmarks -> mesh
vuv = np.zeros((len(me.vertices), 2))
for l in me.loops: vuv[l.vertex_index] = uv[l.index].uv
vpx = np.stack([vuv[:, 0] * (W - 1), (1 - vuv[:, 1]) * (H - 1)], 1)
lm = np.array(json.load(open(S + "np/g_pts.json"))["lm"]); front = vpos[:, 1] < -0.06
for i in [0, 13, 14, 17, 61, 291, 152, 37, 267, 40, 270, 91, 321, 164, 18, 200, 61, 57, 287, 205, 425, 234, 454]:
    d = np.linalg.norm(vpx - lm[i], axis=1); d[~front] = 1e9
    k = np.argsort(d)[:4]; p = vpos[k].mean(0)
    print(i, "px (%.0f,%.0f)" % tuple(lm[i]), "mesh x %.4f y %.4f z %.4f" % tuple(p))
