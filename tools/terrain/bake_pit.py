#!/usr/bin/env python3
"""Борта карьера: уступы с резкой бровкой, скальный откос 64–68°, осыпь под 37° конусами у подошвы, вывалы, берма с валом и мелочью, верхние уступы в суглинке положе и с промоинами.
bake_pit.py <папка --dumpland> <папка выхода>  ->  pit_h.bin, pit_b.bin (доля природного рельефа) в узлах Layout.PIT_BOX, шаг 2 м. Контуры те же, что в игре (съезды и забои врезаются после)."""
import sys, json, numpy as np
from scipy import ndimage as nd
import os; sys.argv = sys.argv[:3]; src, out = sys.argv[1:3]; here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
from landlib import fbm, sm, C, P, F, f4, hs
L = json.load(open(src + '/layout.json')); p = L['pit']; B = L['pit_box']; ang = np.array(L['ang']); nb = int(p['benches']); bh = p['bench_h']; band = (1 - p['floor_e']) / nb
st = 0.5; x1 = np.arange(B['x0'], B['x1'] + st / 2, st); z1 = np.arange(B['z0'], B['z1'] + st / 2, st); X, Z = np.meshgrid(x1, z1)
dx, dz = (X - p['cx']) / p['rx'], (Z - p['cz']) / p['rz']; th = np.arctan2(dz, dx); t = ((th + np.pi) / (2 * np.pi) * 4096) % 4096
A = lambda i: np.interp(t, np.arange(4097), np.append(ang[:, i], ang[0, i]))
e = np.hypot(dx, dz) * (1 - A(0)); rm = np.hypot(p['rx'] * np.cos(th), p['rz'] * np.sin(th))
gx, gz = np.gradient(e, st)[::-1]; rm = np.clip(1 / np.maximum(np.hypot(gx, gz), 1e-5), 80, 460)                         # м на единицу e по нормали к бровке
H = fbm(X * .5, Z * .5, 12.5, 3, seed=40) * 0.45 - bh * nb                                                                   # дно
sx, sz = (X + 352) / 26, (Z + 212) / 15; H -= 1.7 * np.exp(-(sx**2 + sz**2)**2 * .8)                                          # зумпф
jag = fbm(X, Z, 13, 3, 0.55, seed=41) * 1.5 + fbm(X, Z, 38, 3, seed=42) * 2.2 + np.minimum(fbm(X, Z, 6.5, 3, .6, seed=43), .25) * 1.5                                                 # бровка: заколы, следы взрывных рядов
muck = np.abs(fbm(X, Z, 11, 4, .62, seed=44)) * 1.5 * sm(-.1, .45, fbm(X, Z, 48, 3, seed=45)) + fbm(X, Z, 5.5, 2, .6, seed=46) * .35                         # навалы и кучи на бермах
hi = [1 - band * k + (A(1 + k) * band * .3 if k else 0) for k in range(nb + 1)]
F0 = H.copy(); H = np.zeros_like(F0); m = np.ones_like(H, bool)
for k in range(nb):
    top, bot = -bh * k, -bh * (k + 1); soft = 1.0 if k == 0 else (0.45 if k == 1 else 0.0)
    slide = sm(0.32, 0.75, fbm(X, Z, 85, 3, seed=50 + k)) * (1 - soft)                                                        # вывалы
    s = (hi[k] - e) * rm + jag * (0.75 + 0.25 * k / nb) - slide * 4.5                                                          # м от бровки внутрь
    tf = np.where(soft > .5, 1.15, np.where(soft > 0, 1.6, 2.15 + 0.25 * fbm(X, Z, 60, 2, seed=60 + k))) - slide * 0.55
    cone = np.clip(0.5 + 0.9 * fbm(X, Z, 24, 3, seed=70 + k), 0, 1); ht = bh * np.clip((0.06 + 0.42 * cone) * (1 - soft * .6) + slide * 0.28, 0.03, 0.72)
    s1 = (bh - ht) / tf; face = top - tf * s; ta = bot + ht * np.clip(1 - (s - s1) * 0.76 / np.maximum(ht, .1), 0, 1) ** 1.12
    dn = (e - hi[k + 1]) * rm - jag * .75; wr = 1.35 * np.exp(-((dn - 3.4) / 1.35) ** 2) * sm(-0.35, 0.1, fbm(X, Z, 46, 2, seed=80 + k)) * sm(0, 7, s - s1 - ht / .76)      # вал у кромки бермы
    be = bot + np.abs(fbm(X, Z, 9, 4, .6, seed=90 + k)) * 0.75 * np.exp(-np.maximum(s - s1, 0) / 12) + fbm(X, Z, 30, 3, seed=95 + k) * 0.35 + wr + muck
    prof = np.where(s < s1, np.maximum(face, bot), np.maximum(ta, be)); prof = np.where(s < 0, top, prof)
    prof += np.where((s > 0) & (s < s1), fbm(X, Z + 3.1 * prof, 7, 3, .6, seed=100 + k) * 1.1 * np.minimum(1, np.minimum(s, s1 - s) / 1.2), 0)       # выступы и ниши
    if k == nb - 1: prof = np.maximum(prof - np.where(s > s1 + 6, 50, 0), np.where(s > s1, F0, -1e3))                       # последний уступ сходит на дно
    m &= s >= 0; H = np.where(m, prof, H)
# промоины и конусы: капли по сетке 1 м, мягкие породы — сильно, скала — чуть
h1 = nd.gaussian_filter(H, 0.7)[::2, ::2]; N = 1024; q = np.pad(h1, ((0, N - h1.shape[0]), (0, N - h1.shape[1])), mode='edge').astype(f4); q = np.ascontiguousarray(q); K = np.where(q > -14, 1.0, np.where(q > -26, 0.5, 0.10)).astype(f4); K = np.ascontiguousarray(K); dep = np.zeros_like(q)
C.drops(P(q), P(K), P(dep), N, F(1.0), 150000, 60, F(1.6), F(0.08), F(0.2)); D = np.clip(q[:h1.shape[0], :h1.shape[1]] - h1, -1.6, 1.4); print('размыв, м:', D.min().round(2), D.max().round(2))
h2 = (nd.gaussian_filter(H, 1.5)[::4, ::4] + nd.gaussian_filter(D, 0.7)[::2, ::2]).astype('<f4'); b2 = sm(1.0, 1.1, e[::4, ::4]).astype('<f4'); print('узлов', h2.shape, h2.min(), h2.max())
h2.tofile(out + '/pit_h.bin'); b2.tofile(out + '/pit_b.bin')
gy, gx = np.gradient(h2, 2.0); sl = np.degrees(np.arctan(np.hypot(gx, gy))); print('уклон 50/75/90/99:', np.percentile(sl[b2 == 0], [50, 75, 90, 99]).round(1))
import cv2; cv2.imwrite(out + '/hs_pit.png', cv2.resize((hs(h2, 2.0) * 255).astype('u1'), None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR))
j = (len(z1) - 1) // 4 // 2; print('профиль по Z =', z1[::4][j], [round(float(v), 1) for v in h2[j, 18:60]])
