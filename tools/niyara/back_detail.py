"""Анатомическая детализация спины (общие черты, не копия чьей-то фигуры): борозда вдоль позвоночника, ямочки на пояснице, валики мышц-разгибателей,
лопатки. Смещение вдоль нормали, плавные гауссианы. python back_detail.py -- in.blend out.blend (env K — общая сила, 1 = по умолчанию)"""
import bpy, sys, os, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d)); a = sys.argv[sys.argv.index("--") + 1:]; K = E("K", 1.0)
bpy.ops.wm.open_mainfile(filepath=S + a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; c = np.array([v.co[:] for v in me.vertices]); n = np.array([v.normal[:] for v in me.vertices])
sm = lambda v, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((v - lo) / (hi - lo), 0, 1))
g = lambda v, m, s: np.exp(-((v - m) / s) ** 2)
back = sm(n[:, 1], 0.15, 0.6) * sm(c[:, 1], 0.05, 0.10) * (1 - sm(np.abs(c[:, 0]), 0.20, 0.27)); x, z = c[:, 0], c[:, 2]; ax = np.abs(x)
d = np.zeros(len(c))
d -= E("SPINE", 0.0035) * g(x, 0, 0.007) * sm(z, 1.12, 1.20) * (1 - sm(z, 1.50, 1.56))                        # борозда вдоль позвоночника
d -= E("DIMP", 0.0060) * g(ax, 0.050, 0.0095) * g(z, 1.045, 0.0125)                                             # ямочки на пояснице (по бокам крестца)
d += E("ERECT", 0.0022) * g(ax, 0.030, 0.014) * sm(z, 1.06, 1.14) * (1 - sm(z, 1.34, 1.42))                      # валики мышц-разгибателей вдоль борозды
d += E("SCAP", 0.0030) * g(ax, 0.095, 0.030) * g(z, 1.43, 0.045) * sm(ax, 0.045, 0.075)                         # лопатки
d += E("SCAPI", 0.0018) * g(ax, 0.080, 0.012) * g(z, 1.385, 0.010)                                              # нижний угол лопатки
d *= back * K; p = c + n * d[:, None]
for i, v in enumerate(me.vertices): v.co = p[i]
me.update(); print("детализация спины: вершин смещено %d, макс %.1f мм, ямочки −%.1f мм" % ((np.abs(d) > 1e-4).sum(), np.abs(d).max() * 1e3, E("DIMP", 0.006) * 1e3 * K))
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
