"""Ягодицы заново: прежняя форма в области ягодиц сглаживается до нейтральной (меняется только выступ назад, ширина и силуэт сзади
сохраняются), затем строится новый единый объём каждой ягодицы по анатомической схеме: округлая, приподнятая, наибольший выступ
в нижней трети, мягкий переход в поясницу и бок, естественный подворот снизу (без нарисованных линий).
python glute_rebuild.py -- in.blend out.blend  (env AS — сила объёма, ZP — высота вершины, RX, RZU, RZL, CX, P)"""
import bpy, sys, os, numpy as np
from scipy.sparse import coo_matrix
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d)); a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=S + a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; n = len(me.vertices)
c = np.array([v.co[:] for v in me.vertices]); nr = np.array([v.normal[:] for v in me.vertices])
sm = lambda v, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((v - lo) / (hi - lo), 0, 1))
x, y, z = c[:, 0], c[:, 1], c[:, 2]; ax = np.abs(x)
m = sm(z, 0.70, 0.78) * (1 - sm(z, 1.06, 1.14)) * (1 - sm(ax, 0.17, 0.23)) * sm(nr[:, 1], -0.1, 0.25) * sm(y, 0.0, 0.05)       # область ягодиц (сзади)
ed = np.array([e.vertices[:] for e in me.edges]); A = coo_matrix((np.ones(2 * len(ed)), (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), (n, n)).tocsr(); dg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
yn = y.copy()
for _ in range(int(E("NIT", 400))): yn = yn + 0.5 * m * ((A @ yn) / dg - yn)                  # нейтральная основа: только выступ назад
old = y - yn; core = m > 0.8; print("прежний объём ягодиц: наибольший выступ %.1f мм" % (old[core].max() * 1e3))
cx, zp = E("CX", 0.080), E("ZP", 0.890)
def ell(cx_, cz, rx_, ru, rl, pw):
    rz_ = np.where(z > cz, ru, rl); u2_ = ((ax - cx_) / rx_) ** 2 + ((z - cz) / rz_) ** 2; return np.exp(-pw * u2_)
f1 = ell(0.0, 0.915, E("R1X", 0.17), E("R1U", 0.14), E("R1L", 0.085), 1.6)             # общая масса таза сзади (обе ягодицы вместе)
f2 = ell(cx, zp, E("RX", 0.082), E("RZU", 0.12), E("RZL", 0.058), 1.9)                  # каждая ягодица: округлая, вершина в нижней трети
cl = np.exp(-(x / E("CLW", 0.016)) ** 2) * sm(z, 0.79, 0.84) * (1 - sm(z, 0.99, 1.06))     # межъягодичная борозда — естественное разделение
B = E("W1", 0.55) * f1 + E("W2", 0.62) * f2; B = B * (1 - E("CLD", 0.55) * cl)
pk = (np.abs(ax - cx) < 0.012) & (np.abs(z - zp) < 0.012) & core
amp = E("AS", 1.0) * np.median(old[pk]) / max(np.median(B[pk]), 1e-6); new = amp * B
amp = np.median(new[pk])
yy = yn + new * sm(m, 0.0, 0.35)
d = yy - y; print("новый объём: выступ %.1f мм, вершина на высоте %.0f см, правка макс %.1f мм" % (amp * 1e3, zp * 100, np.abs(d).max() * 1e3))
for i, v in enumerate(me.vertices): v.co.y = yy[i]
rc = me.attributes.get("rest_co")
if rc is not None:
    R = np.zeros(n * 3, np.float32); rc.data.foreach_get("vector", R); R = R.reshape(-1, 3); R[:, 1] += d; rc.data.foreach_set("vector", R.ravel())
g = o.modifiers["glute_ring"].node_group                                                                                    # линии «Y» над бороздой — убрать
for nd_ in g.nodes:
    if nd_.type == 'MATH' and nd_.operation == 'MULTIPLY' and not nd_.inputs[1].is_linked and nd_.inputs[0].is_linked and nd_.inputs[0].links[0].from_node.type == 'MATH' and nd_.inputs[0].links[0].from_node.operation == 'EXPONENT' and abs(nd_.inputs[1].default_value + 0.003) < 1e-6: nd_.inputs[1].default_value = 0.0
me.update(); bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
