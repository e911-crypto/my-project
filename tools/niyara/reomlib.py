"""Общие функции для модели Reom (CharMorph-db): суставы и веса скелета Rigify, морфы."""
import os, numpy as np
R = "/home/user/ext/CharMorph-db/characters/reom/"
def _names(z): return bytes(z["names"]).decode().split("\0")
def joints(co):
    """Положения суставов (начала и концы костей) по текущим вершинам базовой сетки: имя → xyz."""
    z = np.load(R + "joints/rigify.npz"); out = {}; k = 0
    for n, c in zip(_names(z), z["cnt"].astype(int)):
        i = z["idx"][k:k + c]; w = z["weights"][k:k + c]; out[n[6:]] = (co[i] * w[:, None]).sum(0) / w.sum(); k += c
    return out
def weights():
    """Веса вершин по деформирующим костям: имя кости → (номера вершин, веса)."""
    z = np.load(R + "weights/rigify.npz"); out = {}; k = 0
    for n, c in zip(_names(z), z["cnt"].astype(int)):
        out[n] = (z["idx"][k:k + c].astype(int), z["weights"][k:k + c].astype(float)); k += c
    return out
def delta(name, n):
    for d in ("L2", "L3"):
        p = R + "morphs/%s/%s" % (d, name)
        if os.path.exists(p + ".npy"): return np.load(p + ".npy").astype(np.float64)
        if os.path.exists(p + ".npz"):
            z = np.load(p + ".npz"); x = np.zeros((n, 3)); x[z["idx"]] = z["delta"]; return x
    raise KeyError(name)
