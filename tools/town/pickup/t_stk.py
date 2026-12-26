import bpy
from uaz_in import *
for x in (-.18, -.172, -.166, -.160, -.15, .15, .160, .166, .172, .18):
    q = dsec(x); o = []
    for y in np.arange(1.05, 1.30, .02):
        s_ = np.where((q[:-1, 1] - y) * (q[1:, 1] - y) <= 0)[0]; z = min(q[k, 0] + (q[k + 1, 0] - q[k, 0]) * (y - q[k, 1]) / (q[k + 1, 1] - q[k, 1] + 1e-12) for k in s_) if len(s_) else 9; o.append(z - SC(np.array([y]))[0])
    print("СТ x %.3f" % x, " ".join("%4.0f" % (v * 1000) for v in o))
