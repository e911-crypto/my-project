import numpy as np; from pcam import load; from imp_lib import ray_px
A, B = load("uaz", "A"), load("uaz", "B")
def onx(c, uv, x): o, d = ray_px(c, uv); t = (x - o[0]) / d[:, 0]; P = o + d * t[:, None]; return P[:, [2, 1]]
def onz(c, uv, z): o, d = ray_px(c, uv); t = (z - o[2]) / d[:, 2]; P = o + d * t[:, None]; return P[:, [0, 1]]
def show(n, c, uv, x, f=onx): print(n, " ".join("%.3f,%.3f" % tuple(q) for q in f(c, uv, x)))
