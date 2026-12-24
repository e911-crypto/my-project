#!/usr/bin/env python3
"""Рельеф степи и мелкосопочника вокруг карьера: сеть балок и промоин по стоку воды, конусы выноса, сопки до горизонта.
bake_land.py <папка с h.bin, zone.bin из --dumpland> <папка выхода>  ->  delta.bin (добавка к базовой высоте, 1001×1001, шаг 2 м), xs.bin, skirt.bin (степь за картой), rock.bin, silt.bin"""
import sys, os, cv2, numpy as np
from scipy import ndimage as nd
src, out = sys.argv[1:3]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landlib import fbm, fluvial, sm, hs, C, P, F, f4
n = 1001; h0 = np.fromfile(src + '/h.bin', '<f4').reshape(n, n); zone = np.fromfile(src + '/zone.bin', 'u1').reshape(n, n)
dz = nd.distance_transform_edt(zone == 0) * 2.0                                   # расстояние до дорог, площадок, карьера и отвала, м
# --- 1. округа 28 × 28 км, шаг 28 м: сопки и долины
N = 1025; dx = 28.0; c = (np.arange(N) - N // 2) * dx; X, Y = np.meshgrid(c, c); R = np.hypot(X, Y)
belt = sm(-0.15, 0.75, fbm(X, Y, 5200, 3, seed=11) + 0.25 * sm(2500, 9000, R)); near = sm(700, 2600, np.hypot(X + 200, Y + 250) + 420 * fbm(X, Y, 1500, 3, seed=12))
U = (0.12 + 2.7 * belt ** 1.2) * (0.16 + 0.84 * near) * (0.75 + 0.5 * fbm(X, Y, 900, 4, seed=13))
H = fbm(X, Y, 1700, 7, 0.5, seed=3) * 14 * (0.4 + 0.6 * near) + 30
H, A = fluvial(H, U, np.ones_like(H), dx, 70, 0.045, 0.46, 0.03)
H -= np.median(H[np.abs(c) < 900][:, np.abs(c) < 900]); print('округа: высоты', H.min().round(1), H.max().round(1), flush=True)
# --- 2. карта и поля вокруг, шаг 2 м, ±1200 м
M = 1201; q = (np.arange(M) - M // 2) * 2.0; x, y = np.meshgrid(q, q); pad = (M - n) // 2
big = nd.map_coordinates(H, [y / dx + N // 2, x / dx + N // 2], order=3)
old = np.pad(h0, pad, mode='edge'); d = np.pad(dz, pad, mode='linear_ramp', end_values=dz.max()); d = np.maximum(d, np.pad(dz, pad, mode='edge'))
ld = np.hypot(x - 700, (y - 470) * 0.7); d = np.minimum(d, np.maximum(0, ld - 118))                    # чаша полигона — рукотворная
rid = fbm(x, y, 520, 4, 0.5, seed=21, ridge=True); mass = sm(-0.1, 0.55, fbm(x, y, 900, 3, seed=22)); hill = mass * (0.35 + 0.65 * sm(-0.1, 0.8, rid)) * sm(70, 380, d)
w = sm(8, 190, d); h = old * (1 - w) + (big * 0.9 + fbm(x, y, 230, 6, 0.5, seed=5) * 5.0) * w
K = sm(5, 45, d); hard = 0.45 + 0.55 * sm(-0.35, 0.45, fbm(x, y, 110, 4, seed=8)); K = K * hard
h4, _ = fluvial(h[::2, ::2], (hill * 1.7)[::2, ::2], K[::2, ::2], 4.0, 60, 0.030, 0.46, 0.035)          # рост сопок под размывом: гребни, лощины, балки
h = h + nd.map_coordinates(h4 - h[::2, ::2], [np.arange(M)[:, None] / 2 + 0 * x, np.arange(M)[None, :] / 2 + 0 * x], order=3) + fbm(x, y, 34, 4, 0.55, seed=6) * 0.9 * w
h, A = fluvial(h, np.zeros_like(h), K, 2.0, 14, 0.0075, 0.5, 0.02)
h = np.ascontiguousarray(h, f4); dep = np.zeros_like(h); Kf = np.ascontiguousarray(K, f4)
C.drops(P(h), P(Kf), P(dep), M, F(2.0), 420000, 90, F(3.2), F(0.22), F(0.18)); C.slump(P(h), P(Kf), M, F(2.0), 12, F(0.75))
s = nd.gaussian_filter(h, 0.6); h = np.where(K > 0, s, h)
new = h[pad:-pad, pad:-pad]; delta = np.where(zone == 0, new - h0, 0).astype(f4); delta *= sm(3, 14, dz).astype(f4)
nw = h0 + delta; gy, gx = np.gradient(nw, 2.0); sl = np.degrees(np.arctan(np.hypot(gx, gy))); nat = zone == 0
print('степь: высоты', nw[nat].min().round(1), nw[nat].max().round(1), 'уклон 50/95/99,5 %', np.percentile(sl[nat], [50, 95, 99.5]).round(1), 'у дорог (<14 м) добавка', np.abs(delta[(dz < 14) & nat]).max().round(2))
lap = nd.gaussian_filter(nw, 9) - nd.gaussian_filter(nw, 1.5)
dc = dep[pad:-pad, pad:-pad]; rock = np.clip(sm(9, 24, sl) * 0.6 + sm(0.25, 1.1, -lap) * 0.8 + sm(6, 22, nw) * 0.25, 0, 1) * nat
silt = np.clip(sm(0.05, 0.6, nd.gaussian_filter(dc, 1.2)) * 0.6 + sm(4.2, 6.2, np.log10(A[pad:-pad, pad:-pad] + 1)) * 0.7, 0, 1) * nat
# --- 3. степь за картой: узлы неравномерной сетки
o = np.concatenate([np.arange(1025, 3001, 25), np.arange(3060, 6001, 60), np.arange(6250, 14001, 250)]).astype(float); xs = np.concatenate([-o[::-1], np.arange(-1000, 1001, 20), o])
sx, sy = np.meshgrid(xs, xs); e = np.maximum(np.abs(sx), np.abs(sy)); far = nd.map_coordinates(H, [sy / dx + N // 2, sx / dx + N // 2], order=3, mode='nearest') * 0.9 + fbm(sx, sy, 210, 3, 0.55, seed=5) * 5
nearh = nd.map_coordinates(np.pad(nw, pad, mode='constant') * 0 + np.where(np.pad(np.ones_like(nw, bool), pad), np.pad(nw, pad), h), [(np.clip(sy, -1200, 1200)) / 2 + M // 2, (np.clip(sx, -1200, 1200)) / 2 + M // 2], order=1)
t = sm(1020, 1190, e); sk = np.where(e < 1200, nearh * (1 - t) + far * t, far)
os.makedirs(out, exist_ok=True)
for nm, a in (('delta', delta), ('xs', xs), ('skirt', sk)): a.astype('<f4').tofile(f'{out}/{nm}.bin')
for nm, a in (('rock', rock), ('silt', silt)): (a * 255).astype('u1').tofile(f'{out}/{nm}.bin')
im = cv2.cvtColor((hs(nw, 2) * 255).astype('u1'), cv2.COLOR_GRAY2BGR); im[zone == 3] = (im[zone == 3] * .6 + [0, 60, 100]).astype('u1'); cv2.imwrite(out + '/hs_map.png', im); cv2.imwrite(out + '/hs_far.png', (hs(H, dx) * 255).astype('u1'))
