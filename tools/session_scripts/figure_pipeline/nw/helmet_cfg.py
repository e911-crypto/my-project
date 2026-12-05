"""Общие параметры каски (СОМЗ-55, как в игре): посадка по голове модели и ограничение волос внутренним объёмом каски."""
import math, numpy as np
PROF = [(0.118, -0.012), (0.122, 0.008), (0.120, 0.034), (0.113, 0.062), (0.101, 0.088), (0.080, 0.109), (0.051, 0.122), (0.020, 0.128), (0.0, 0.129)]
KX, KY = 0.88, 1.06
def cfg(body, T, s):
    gi = body.vertex_groups["head"].index
    P = np.array([body.matrix_world @ v.co for v in body.data.vertices if any(g.group == gi and g.weight > 0.5 for g in v.groups)])
    b = (P[:, 2] > T[2] + 0.03) & (P[:, 2] < T[2] + 0.10)
    hw = float(np.abs(P[b, 0]).max()); yf, yb = float(P[b, 1].min()), float(P[b, 1].max()); hd = (yb - yf) / 2
    f = max((hw + 0.017) / ((0.122 - 0.004) * KX), (hd + 0.017) / ((0.122 - 0.004) * KY))
    return {"f": f, "z0": float(T[2] + 0.047), "cy": (yf + yb) / 2 + 0.004, "tilt": math.radians(-6.0), "hw": hw, "hd": hd}
def _rot(P, a):
    c, s_ = math.cos(a), math.sin(a); Q = P.copy(); Q[..., 1] = P[..., 1] * c - P[..., 2] * s_; Q[..., 2] = P[..., 1] * s_ + P[..., 2] * c; return Q
def to_world(L, c):          # локальные координаты каски (м, до масштаба) -> мир
    Q = _rot(np.asarray(L, float) * c["f"], c["tilt"]); Q[..., 1] += c["cy"]; Q[..., 2] += c["z0"]; return Q
def clamp(P, c, gap=0.007):  # точки прядей — внутрь каски (выше ободка), ниже ободка волосы свободны
    def sm(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
    Q = P.astype(float).copy(); Q[..., 1] -= c["cy"]; Q[..., 2] -= c["z0"]; Q = _rot(Q, -c["tilt"]) / c["f"]
    hs = np.array([p[1] for p in PROF]); rs = np.array([p[0] for p in PROF]) - 0.004 - gap / c["f"]
    h = Q[..., 2]; w = sm((h + 0.030) / 0.020)
    zt = 0.129 - 0.004 - gap / c["f"]; hz = np.minimum(h, zt)
    ra = np.maximum(np.interp(hz, hs, rs), 0.004)
    rho = np.sqrt((Q[..., 0] / KX) ** 2 + (Q[..., 1] / KY) ** 2) + 1e-9
    k = np.minimum(1.0, ra / rho)
    Qn = Q.copy(); Qn[..., 0] *= k; Qn[..., 1] *= k; Qn[..., 2] = hz
    Q = Q + (Qn - Q) * w[..., None]
    R = _rot(Q * c["f"], c["tilt"]); R[..., 1] += c["cy"]; R[..., 2] += c["z0"]; return R.astype(P.dtype)
