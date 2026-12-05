"""Уши по кадру в повороте: крупнее и сильнее отстоят от головы. Меняются только вершины ушных раковин (по весам костей уха),
плавно по весу. SCALE — общий масштаб, WIDE — растяжение по ширине раковины (наружу-назад). python reom_ear.py -- src dst"""
import bpy, sys, os, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; SC = float(os.environ.get("SCALE", 1.07)); WD = float(os.environ.get("WIDE", 1.22))
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); W = RL.weights()
for sd in ("L", "R"):
    w = np.zeros(len(co))
    for n, (idx, ww) in W.items():
        if n.startswith("DEF-ear.%s" % sd): w[idx] += ww
    m = w > 0.02; k = np.clip((w - 0.02) / 0.5, 0, 1); k = k * k * (3 - 2 * k)
    core = w > 0.6; cen = co[core].mean(0); base = co[m & (w < 0.35)].mean(0)                  # основание уха у головы
    C = np.cov((co[core] - cen).T); ev, evec = np.linalg.eigh(C); ax_h = evec[:, 2]              # высота раковины
    ax_w = evec[:, 1]; ax_w = ax_w if np.dot(ax_w, cen - base) > 0 else -ax_w                    # ширина: от основания наружу-назад
    d = co - base; new = base + d * SC + np.outer(d @ ax_w, ax_w) * (WD - 1.0) * SC
    before = (co[core] @ ax_h).max() - (co[core] @ ax_h).min(); co[m] = co[m] + (new[m] - co[m]) * k[m][:, None]
    after = (co[core] @ ax_h).max() - (co[core] @ ax_h).min()
    print("ухо %s: высота раковины %.1f → %.1f мм; вершин %d" % (sd, before * 1e3, after * 1e3, int(m.sum())))
for v, c in zip(me.vertices, co): v.co = c
bpy.ops.wm.save_as_mainfile(filepath=a[1])
