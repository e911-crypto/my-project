"""Общее для расчёта рельефа: шум по координатам мира, сборка и вызов erode.c, отмывка"""
import os, ctypes, subprocess, numpy as np
from scipy import ndimage as nd
here = os.path.dirname(os.path.abspath(__file__)); so = here + '/erode.so'
if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(here + '/erode.c'): subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', here + '/erode.c', '-o', so, '-lm'])
C = ctypes.CDLL(so); f4 = np.float32; F = ctypes.c_float; P = lambda a: a.ctypes.data_as(ctypes.c_void_p)
def fbm(X, Y, L, oct=5, gain=0.5, seed=1, ridge=False):
    """шум по координатам мира (одинаковый на любой сетке)"""
    r = np.random.default_rng(seed); s = np.zeros_like(X, dtype=np.float64); a = 1.0; t = 0.0
    for o in range(oct):
        g = r.random((256, 256)); g = nd.gaussian_filter(g, 0.7, mode='wrap'); g = (g - g.mean()) / g.std() / 2.2; ox, oy = r.random(2) * 256
        v = nd.map_coordinates(g, [Y / L + oy, X / L + ox], order=3, mode='grid-wrap'); s += a * ((1 - 2 * np.abs(v)) if ridge else v); t += a; a *= gain; L /= 2.03
    return s / t
def fluvial(h, U, K, dx, st, k, m, D):
    h = np.ascontiguousarray(h, f4); A = np.zeros_like(h); C.fluvial(P(h), P(np.ascontiguousarray(U, f4)), P(np.ascontiguousarray(K, f4)), P(A), h.shape[0], F(dx), st, F(k), F(m), F(D)); return h, A
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def hs(h, dx, az=315, al=38):
    gy, gx = np.gradient(h, dx); a, e = np.radians(az), np.radians(al); return np.clip((np.sin(e) + (-gx * np.sin(a) + gy * np.cos(a)) * np.cos(e)) / np.sqrt(1 + gx**2 + gy**2), 0, 1)
