"""Форма ягодиц и бёдер «яблоко» вместо «груши»: объём ягодиц поднимается выше и становится круглее, под ягодицами — подтянуто
(чёткая складка), «галифе» на боках бёдер уменьшается; таз и живот спереди не трогаются. Плавные поля сдвигов по нормали.
python glute_shape.py -- src.blend dst.blend   (env: A_UP, A_LOW, A_SIDE, A_HIP — амплитуды, мм)"""
import bpy, sys, os, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; E_ = lambda k, d: float(os.environ.get(k, d)) * 1e-3
A_UP, A_LOW, A_SIDE, A_HIP = E_("A_UP", 14), E_("A_LOW", -9), E_("A_SIDE", -12), E_("A_HIP", 4)
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); n = len(co)
me.update(); N = np.array([v.normal[:] for v in me.vertices]); J = RL.joints(co); zh = float(J["thigh.L_head"][2]); yc = float(J["spine_head"][1]); W = RL.weights()
wa = np.zeros(n); tot = np.zeros(n)
for nm, (i, w) in W.items():
    if not nm.startswith("DEF-"): continue
    tot[i] += w
    if any(k in nm for k in ("upper_arm", "forearm", "hand", "palm", "f_", "thumb")): wa[i] += w
body = (wa / np.maximum(tot, 1e-9)) < 0.1
ax = np.abs(co[:, 0]); dz = co[:, 2] - zh; back = np.clip(N[:, 1], 0, 1) * (co[:, 1] > yc - 0.02); side = np.clip(np.abs(N[:, 0]), 0, 1)
g = lambda x, s: np.exp(-(x / s) ** 2)
d_up = A_UP * g(ax - 0.075, 0.065) * g(dz + 0.035, 0.065) * back                       # верх и середина ягодиц — назад (выше и круглее)
d_low = A_LOW * g(ax - 0.08, 0.055) * g(dz + 0.135, 0.045) * back                      # низ ягодиц / начало бедра сзади — подтянуть
d_side = A_SIDE * g(ax - 0.19, 0.05) * g(dz + 0.10, 0.055) * side * (ax > 0.10)        # «галифе» сбоку бедра — внутрь
d_hip = A_HIP * g(ax - 0.18, 0.05) * g(dz + 0.00, 0.045) * side * (ax > 0.10)          # бок таза на уровне сустава — чуть наружу (плавная линия)
d = (d_up + d_low + d_side + d_hip) * body
new = co + N * d[:, None]
for v, c in zip(me.vertices, new): v.co = c
me.update(); print("форма ягодиц: сдвиги по нормали от %+.1f до %+.1f мм (вершин изменено %d)" % (d.min() * 1e3, d.max() * 1e3, int((np.abs(d) > 2e-4).sum())))
def prof(P, tag):
    print(tag)
    for z_ in range(9, -25, -3):
        m = body & (np.abs(P[:, 2] - (zh + z_ / 100)) < 0.01); b = m & (np.abs(P[:, 0]) < 0.14)
        if m.any() and b.any(): print("   %+3d см от сустава: назад %4.0f мм, полуширина %4.0f мм" % (z_, (P[b, 1].max() - yc) * 1e3, P[m, 0].max() * 1e3))
if os.environ.get("PROF"): prof(co, "было:"); prof(new, "стало:")
bpy.ops.wm.save_as_mainfile(filepath=a[1])
