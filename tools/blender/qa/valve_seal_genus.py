"""Герметичность и род литого корпуса клапана по его полю расстояний (шаг 4 «ПОРЯДКА МОДЕЛИРОВАНИЯ»).
Запуск: MOD=hd785_hyd_demand [VOX=0.6] [BLEND=<сборка> NAME=hyd_dv_body1] python3 valve_seal_genus.py
Модуль даёт body_sdf(u, w, v) и seal_caps(u, v, w) (мм) и размеры L, VB, WB.
1) Герметичность: воксели корпуса ∪ заглушки штатных отверстий; пустые воксели, не связанные с наружным воздухом, — внутренняя
   полость. Утечка — если ось золотника (контрольная точка AX) оказалась в наружной области. Мин. стенка — расстояние от
   внутренней полости до наружной области по вокселям.
2) Род: по вокселям корпуса (эйлерова характеристика кубического комплекса χ = V − E + F − C, род = 1 − (χ − полости)) и по сетке
   (BLEND, NAME: χ = V − E + F) — два независимых способа; расхождение — щель или лишний проход."""
import importlib
import os
import sys

import numpy as np
from scipy import ndimage as nd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy  # noqa: E402,F401  (bmesh доступен только после bpy)
M = importlib.import_module(os.environ["MOD"])
h = float(os.environ.get("VOX", "0.6"))
pad = 6.0
U = np.arange(-pad - 12, M.L + pad + 12, h) + 0.0131
Vv = np.arange(-pad - 12, M.VB + pad, h) + 0.0173
Ww = np.arange(-pad - 12, M.WB + pad, h) + 0.0097
sh = (len(U), len(Vv), len(Ww))
solid = np.zeros(sh, bool); caps = np.zeros(sh, bool)
for i in range(0, len(U), 16):                                       # по слоям — память
    uu, vv, ww = np.meshgrid(U[i:i + 16], Vv, Ww, indexing="ij")
    a, b, c = uu.ravel(), vv.ravel(), ww.ravel()
    solid[i:i + 16] = (M.body_sdf(a, c, b) < 0).reshape(uu.shape)
    caps[i:i + 16] = (M.seal_caps(a, b, c) < 0).reshape(uu.shape)
print("вокселей корпуса %d (%.2f дм³ при %.1f мм)" % (solid.sum(), solid.sum() * h ** 3 / 1e6, h))
# 1) герметичность
occ = solid | caps
lab, n = nd.label(~occ)
outside = lab[0, 0, 0]
inner = (lab != outside) & ~occ
iu = int(np.argmin(np.abs(U - M.L / 2))); iv = int(np.argmin(np.abs(Vv - M.AX[0]))); iw = int(np.argmin(np.abs(Ww - M.AX[1])))
probe = lab[iu, iv, iw]
print("пустых областей %d; полость у оси золотника: метка %d, наружная — %d" % (n, probe, outside))
print("LEAK %d" % int(probe == outside))
if probe != outside:
    dist = nd.distance_transform_edt(~(lab == outside)) * h          # расстояние до наружного воздуха (через заглушки не считается:
    cav = lab == probe                                               # у заглушённых граней стенки нет — там штатные отверстия)
    near_cap = nd.binary_dilation(caps, iterations=max(1, int(round(3.0 / h))))
    wall = dist[cav & ~near_cap]
    print("полость %.1f см³; наименьшая стенка до наружного воздуха (вне заглушённых граней) %.1f мм" % (cav.sum() * h ** 3 / 1e3, wall.min() - h / 2))
    others = [k for k in range(1, n + 1) if k not in (outside, probe)]
    print("прочих замкнутых полостей %d (глухие отверстия под заглушками), объём %.1f см³" % (len(others), sum((lab == k).sum() for k in others) * h ** 3 / 1e3))
# 2) род по вокселям: кубический комплекс замкнутых вокселей
S = np.pad(solid, 1)
def cnt_vertices(s):
    v = np.zeros(tuple(x + 1 for x in s.shape), bool)
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                v[dx:dx + s.shape[0], dy:dy + s.shape[1], dz:dz + s.shape[2]] |= s
    return int(v.sum())
def cnt_edges(s, ax):
    sh_ = [x + 1 for x in s.shape]; sh_[ax] -= 1
    e = np.zeros(sh_, bool)
    o = [a for a in range(3) if a != ax]
    for d1 in (0, 1):
        for d2 in (0, 1):
            sl = [slice(None)] * 3
            sl[o[0]] = slice(d1, d1 + s.shape[o[0]]); sl[o[1]] = slice(d2, d2 + s.shape[o[1]]); sl[ax] = slice(0, s.shape[ax])
            e[tuple(sl)] |= s
    return int(e.sum())
def cnt_faces(s, ax):
    sh_ = list(s.shape); sh_[ax] += 1
    f = np.zeros(sh_, bool)
    for d in (0, 1):
        sl = [slice(None)] * 3; sl[ax] = slice(d, d + s.shape[ax])
        f[tuple(sl)] |= s
    return int(f.sum())
chi = cnt_vertices(S) - sum(cnt_edges(S, a) for a in range(3)) + sum(cnt_faces(S, a) for a in range(3)) - int(S.sum())
labs, ncomp = nd.label(S)
lab_e, ne = nd.label(~S)
cav = ne - 1                                                        # замкнутые полости в теле (кроме наружной области)
g_vox = ncomp - (chi - cav)                                         # χ = компоненты − род + полости
print("воксели: компонент %d, полостей %d, χ %d → род %d" % (ncomp, cav, chi, g_vox))
if os.environ.get("BLEND"):
    import bmesh
    bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"])
    o = next(o for o in bpy.data.objects if o.name.startswith(os.environ.get("NAME", "")))
    bm = bmesh.new(); bm.from_mesh(o.data)
    V, E, F = len(bm.verts), len(bm.edges), len(bm.faces)
    seen = set(); comps = 0
    for f in bm.faces:
        if f.index in seen:
            continue
        comps += 1; st = [f]; seen.add(f.index)
        while st:
            g = st.pop()
            for e in g.edges:
                for q in e.link_faces:
                    if q.index not in seen:
                        seen.add(q.index); st.append(q)
    chi_m = V - E + F
    print("сетка %s: оболочек %d, χ %d → род %d (при одной оболочке)" % (o.name[:30], comps, chi_m, (2 * comps - chi_m) // 2))
