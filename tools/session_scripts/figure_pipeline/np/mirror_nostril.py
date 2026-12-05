import bpy, numpy as np, cv2
from scipy.spatial import cKDTree
from mathutils import Vector
from PIL import Image
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
bpy.ops.wm.open_mainfile(filepath=S + "np/figure_head_nosephoto.blend")
face = bpy.data.objects["face"]; me = face.data; uv = me.uv_layers.active.data
img = bpy.data.images["head_a_photo"]; W, H = img.size
tex = np.array(img.pixels[:], np.float32).reshape(H, W, 4)[::-1, :, :3].copy()      # сверху вниз
mw = face.matrix_world; mi = mw.inverted()
vpos = np.array([(mw @ v.co)[:] for v in me.vertices])
A_AX = -0.0031                                          # ось симметрии — ось кончика носа
def sm(t): return np.where(t <= 0, 0.0, np.where(t >= 1, 1.0, t * t * (3 - 2 * t)))
def weight(x, z):
    wz = sm((-z - 0.020) / 0.010)                       # зона: ниже переносицы (кончик, ноздри)
    wx = 1.0 - sm((np.abs(x - A_AX) - 0.017) / 0.008)   # затухание к щекам
    wlow = 1.0 - sm((-z - 0.045) / 0.006)               # снизу — только до основания носа (не трогаем губы и подбородок)
    return wz * wx * wlow
# ---- растеризация области носа: координаты сетки (x, z) для каждого пикселя текстуры
Xb = np.full((H, W), np.nan, np.float32); Zb = np.full((H, W), np.nan, np.float32)
for tri in me.loop_triangles:
    vi = list(tri.vertices); p = vpos[vi]; cen = p.mean(0)
    if not (-0.032 < cen[0] < 0.028 and -0.060 < cen[2] < -0.012 and cen[1] < -0.078): continue
    q = np.array([[uv[l].uv[0] * (W - 1), (1 - uv[l].uv[1]) * (H - 1)] for l in tri.loops])
    x0, x1 = int(np.floor(q[:, 0].min())), int(np.ceil(q[:, 0].max())); y0, y1 = int(np.floor(q[:, 1].min())), int(np.ceil(q[:, 1].max()))
    xs, ys = np.meshgrid(np.arange(max(x0, 0), min(x1, W - 1) + 1), np.arange(max(y0, 0), min(y1, H - 1) + 1))
    den = (q[1, 1] - q[2, 1]) * (q[0, 0] - q[2, 0]) + (q[2, 0] - q[1, 0]) * (q[0, 1] - q[2, 1])
    if abs(den) < 1e-9: continue
    a = ((q[1, 1] - q[2, 1]) * (xs - q[2, 0]) + (q[2, 0] - q[1, 0]) * (ys - q[2, 1])) / den
    b = ((q[2, 1] - q[0, 1]) * (xs - q[2, 0]) + (q[0, 0] - q[2, 0]) * (ys - q[2, 1])) / den
    c = 1 - a - b; ins = (a >= -0.02) & (b >= -0.02) & (c >= -0.02)
    Xb[ys[ins], xs[ins]] = (a * p[0, 0] + b * p[1, 0] + c * p[2, 0])[ins]
    Zb[ys[ins], xs[ins]] = (a * p[0, 2] + b * p[1, 2] + c * p[2, 2])[ins]
cov = ~np.isnan(Xb)
yy, xx = np.nonzero(cov)
X = Xb[yy, xx]; Z = Zb[yy, xx]
left = X < A_AX
tree = cKDTree(np.stack([X[left], Z[left]], 1)); lidx = np.nonzero(left)[0]
right = np.nonzero(~left)[0]
w = weight(X[right], Z[right])
d, k = tree.query(np.stack([2 * A_AX - X[right], Z[right]], 1))
ok = (d < 0.0008) & (w > 0)
src_px = lidx[k[ok]]
new = tex.copy()
ry, rx = yy[right[ok]], xx[right[ok]]
new[ry, rx] = tex[ry, rx] * (1 - w[ok][:, None]) + tex[yy[src_px], xx[src_px]] * w[ok][:, None]
print("texture px mirrored:", int(ok.sum()))
rgba = np.dstack([new.clip(0, 1), np.ones((H, W), np.float32)])[::-1].reshape(-1)
img.pixels = rgba.tolist(); img.update()
Image.fromarray((new.clip(0, 1) * 255).astype(np.uint8)).save(S + "np/tex_nosesym.png")
# ---- геометрия кончика: правая часть = зеркало левой (с затуханием)
front = np.nonzero(vpos[:, 1] < -0.078)[0]
fl = front[vpos[front, 0] < A_AX]
vt = cKDTree(vpos[fl])
moved = 0; maxd = 0.0
for i in front:
    p = vpos[i]
    if p[0] <= A_AX: continue
    wv = float(weight(p[0], p[2]))
    if wv <= 0: continue
    dist, j = vt.query([2 * A_AX - p[0], p[1], p[2]])
    if dist > 0.0015: continue
    pl = vpos[fl[j]]; target = np.array([2 * A_AX - pl[0], pl[1], pl[2]])
    q = p * (1 - wv) + target * wv
    me.vertices[i].co = mi @ Vector(q); moved += 1; maxd = max(maxd, float(np.linalg.norm(q - p)))
me.update()
print("vertices mirrored:", moved, "max move mm: %.2f" % (maxd * 1000))
bpy.ops.wm.save_as_mainfile(filepath=S + "np/figure_head_nosesym.blend")
