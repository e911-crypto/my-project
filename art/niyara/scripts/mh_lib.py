"""MakeHuman (MPFB2, CC0): базовая сетка hm08 и цели (targets). Координаты MH: дм, Y вверх, лицо +Z → Blender: м, Z вверх, лицо −Y."""
import numpy as np, gzip, glob, os
D = "/tmp/claude-0/s/704453742176/scratchpad/mh/mpfb2/src/mpfb/data/"
def load_base():
    V = []; F = {}; g = None
    for ln in open(D + "3dobjs/base.obj"):
        if ln.startswith("v "): V.append([float(x) for x in ln.split()[1:4]])
        elif ln.startswith("g "): g = ln.split()[1]
        elif ln.startswith("f "): F.setdefault(g, []).append([int(t.split("/")[0]) - 1 for t in ln.split()[1:]])
    return np.array(V), F
def load_target(path, n):
    T = np.zeros((n, 3), np.float32)
    with gzip.open(path, "rt") as f:
        for ln in f:
            p = ln.split()
            if len(p) == 4 and not ln.startswith("#"): T[int(p[0])] = [float(p[1]), float(p[2]), float(p[3])]
    return T
def to_world(X): return np.c_[X[:, 0], -X[:, 2], X[:, 1]] * 0.1
def tris(F, groups=("body",)):
    T = []
    for g in groups:
        for f in F[g]:
            for k in range(1, len(f) - 1): T.append((f[0], f[k], f[k + 1]))
    return np.array(T)
