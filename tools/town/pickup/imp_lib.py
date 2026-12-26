"""Кузов неявной поверхностью: F(x, y, z) < 0 внутри. Лист любой панели — луч в заданном направлении до поверхности, поэтому крыло, бампер и капот плавно переходят за углы.
Точки контуров можно брать прямо с фото: луч камеры до поверхности. Пользуются модели пикапов."""
import numpy as np
from body_lib import pchip
def smax(a, b, r): u, v = np.maximum(a + r, 0), np.maximum(b + r, 0); return np.minimum(-r, np.maximum(a, b)) + np.hypot(u, v)
def smin(a, b, r): return -smax(-a, -b, r)
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
class tab:      # гладкая таблица значений
    def __init__(s, x, y): s.x, s.y = np.asarray(x, float), np.asarray(y, float); s.q = np.linspace(s.x[0], s.x[-1], 4000); s.v = pchip(s.x, s.y, s.q)
    def __call__(s, x): return np.interp(x, s.q, s.v)
def grad(F, P, e=4e-4):
    o = np.zeros_like(P)
    for i in range(3): d = np.zeros(3); d[i] = e; o[..., i] = F(P + d) - F(P - d)
    return o / np.maximum(np.linalg.norm(o, axis=-1, keepdims=True), 1e-12)
def hit(F, O, D, L=2., n=160):      # первый вход луча O + D·t, t ∈ 0…L
    O, D = np.broadcast_arrays(np.asarray(O, float), np.asarray(D, float)); sh = O.shape; O, D = O.reshape(-1, 3), D.reshape(-1, 3); T = np.linspace(0, L, n); out = np.zeros(len(O)); bad = 0
    for k in range(0, len(O), 20000):
        o, d = O[k:k + 20000], D[k:k + 20000]; f = F(o[:, None] + d[:, None] * T[None, :, None]); s = f < 0; i = np.where(s.any(1), s.argmax(1), n - 1); bad += int((~s.any(1)).sum()); i = np.maximum(i, 1); a, b = T[i - 1], T[i]
        for _ in range(26): m = (a + b) / 2; g = F(o + d * m[:, None]) < 0; b = np.where(g, m, b); a = np.where(g, a, m)
        out[k:k + 20000] = (a + b) / 2
    if bad and bad > len(O) * .002: print("луч мимо поверхности: %d из %d" % (bad, len(O)))
    return (O + D * out[:, None]).reshape(sh)
class Proj:      # поверхность как функция (s, t); n(s, t) — нормаль; uv(P) — куда ложится точка
    def __init__(s, F, make, uv, L=2.): s.F, s.make, s.uv, s.L = F, make, uv, L
    def __call__(s, a, b): a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); O, D = s.make(a, b); return hit(s.F, O, D, s.L)
    def n(s, a, b): return grad(s.F, s(a, b))
def st(*a): return np.stack(np.broadcast_arrays(*a), -1)
def side(F, x=1.6): return Proj(F, lambda a, b: (st(x + 0 * a, b, -a), np.array([-1., 0, 0])), lambda P: np.stack([-P[..., 2], P[..., 1]], -1), x)      # левый борт
def top(F, y=2.4, L=2.): return Proj(F, lambda a, b: (st(b, y + 0 * a, a), np.array([0, -1., 0])), lambda P: np.stack([P[..., 2], P[..., 0]], -1), L)
def front(F, z=2.8, L=2.5): return Proj(F, lambda a, b: (st(a, b, z + 0 * a), np.array([0, 0, -1.])), lambda P: np.stack([P[..., 0], P[..., 1]], -1), L)
def rear(F, z=-3.4, L=2.5): return Proj(F, lambda a, b: (st(-a, b, z + 0 * a), np.array([0, 0, 1.])), lambda P: np.stack([-P[..., 0], P[..., 1]], -1), L)
def diag(F, deg=45., R=1.6, c=(0., 0.)):      # борт — верх: направление в плоскости x–y под углом deg к горизонту; c — (x, y) точки, через которую идут лучи
    a = np.radians(deg); d = np.array([np.cos(a), np.sin(a), 0]); u = np.array([-np.sin(a), np.cos(a), 0]); C = np.array([c[0], c[1], 0])
    return Proj(F, lambda p, q: (C + d * R + u * q[..., None] - np.array([0, 0, 1.]) * p[..., None], -d), lambda P: np.stack([-P[..., 2], (P - C) @ u], -1), R + .6)
def slant(F, deg, R=2.2, c=(0., 0.)):      # перёд — борт: направление в плоскости x–z, deg от «вперёд» к левому борту
    a = np.radians(deg); d = np.array([np.sin(a), 0, np.cos(a)]); u = np.array([np.cos(a), 0, -np.sin(a)]); C = np.array([c[0], 0, c[1]])
    return Proj(F, lambda p, q: (C + d * R + u * p[..., None] + np.array([0, 1., 0]) * q[..., None], -d), lambda P: np.stack([(P - C) @ u, P[..., 1]], -1), R + .6)
def wrap(F, zc, R=1., xc=0., Rm=2.6, back=False):      # вокруг отвесной оси (xc, zc): s = угол · R от направления вперёд (назад) к левому борту
    g = -1. if back else 1.
    def mk(a, b): w = a / R; d = st(np.sin(w) * g, 0 * w, np.cos(w) * g); return st(xc + 0 * a, b, zc + 0 * a) + d * Rm, -d
    return Proj(F, mk, lambda P: np.stack([np.arctan2((P[..., 0] - xc) * g, (P[..., 2] - zc) * g) * R, P[..., 1]], -1), Rm)
def lift(p, h):      # та же поверхность, поднятая на h(s, t) или h метров
    q = Proj(p.F, p.make, p.uv, p.L); q.__class__ = Lift; q.h = h; q.b = p; return q
class Lift(Proj):
    def __call__(s, a, b): P = s.b(a, b); return P + grad(s.F, P) * np.asarray(s.h(a, b) if callable(s.h) else s.h)[..., None]
    def n(s, a, b, e=.0015):
        if not callable(s.h): return s.b.n(a, b)
        a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); q = np.cross(s(a + e, b) - s(a - e, b), s(a, b + e) - s(a, b - e)); return q / np.maximum(np.linalg.norm(q, axis=-1, keepdims=True), 1e-12)
def ray_px(cam, uv):      # луч камеры через точку фото
    p, sz = cam; uv = np.asarray(uv, float); f = np.exp(p[0]) * 1000; cy, sy, cp, sp, cr, sr = np.cos(p[1]), np.sin(p[1]), np.cos(p[2]), np.sin(p[2]), np.cos(p[3]), np.sin(p[3])
    fw = np.array([sy * cp, sp, cy * cp]); r = np.cross(fw, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, fw); r, u = cr * r + sr * u, -sr * r + cr * u
    d = fw + r * ((uv[..., :1] - sz[0] / 2) / f) - u * ((uv[..., 1:] - sz[1] / 2) / f); return p[4:7], d / np.linalg.norm(d, axis=-1, keepdims=True)
def from_px(F, cam, uv, near=2.): o, d = ray_px(cam, uv); near = max(near, np.linalg.norm(o) - 4.); return hit(F, o + d * near, d, 6., 500)
