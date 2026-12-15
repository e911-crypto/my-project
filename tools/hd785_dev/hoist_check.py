import sys, os, json
sys.path.insert(0, '/home/user/my-project/tools/blender'); sys.path.insert(0, '/tmp/claude-0/s/704453742176/scratchpad'); sys.path.insert(0, '/tmp/claude-0/s/704453742176/scratchpad/bodyfix3')
import bpy
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
import mlib, lights_overlap as LO, body_views as BV
mlib.reset(); M = mlib.std_mats(); C = mlib.collection('c'); H = mlib.collection('h')
import hd785_frame as HF, hd785_hoist as HH
fr = HF.build_frame(C, M); HH.build_frame_bracket(C, M)
hs = HH.build_hoist(H, M)
body = BV.place(BV.imp('/tmp/claude-0/s/704453742176/scratchpad/vb_pads/hd785_body.glb'), Matrix.Translation(BV.B(*BV.PIV)))
others = [o for o in C.objects if o.type == 'MESH'] + [o for o in body if o.type == 'MESH']
def data(o):
    V, T, _ = LO.mesh_tris([o]); return V, T, BVHTree.FromPolygons([tuple(v) for v in V], [tuple(t) for t in T], all_triangles=True)
def pair(a, b, Da, Db):
    (AV, AT, at), (BV_, BT, bt) = Da, Db
    if (AV.max(0) < BV_.min(0) - 1e-4).any() or (AV.min(0) > BV_.max(0) + 1e-4).any(): return None
    cand = at.overlap(bt)
    if not cand: return None
    P = np.array(cand); x, y = P[:, 0], P[:, 1]; A_, B_ = AV[AT[x]], BV_[BT[y]]
    hit = np.zeros(len(P), bool)
    for k in range(3):
        hit |= LO.seg_hits(A_[:, k], A_[:, (k + 1) % 3], B_[:, 0], B_[:, 1], B_[:, 2]); hit |= LO.seg_hits(B_[:, k], B_[:, (k + 1) % 3], A_[:, 0], A_[:, 1], A_[:, 2])
    Hh = np.where(hit)[0]
    if not len(Hh): return None
    d = 0.0
    for vi in set(int(v) for h in Hh for v in AT[x[h]]):
        if LO.inside(bt, AV[vi]): d = max(d, bt.find_nearest(tuple(AV[vi]))[3])
    for vj in set(int(v) for h in Hh for v in BT[y[h]]):
        if LO.inside(at, BV_[vj]): d = max(d, at.find_nearest(tuple(BV_[vj]))[3])
    return len(Hh), d * 1000
HD = {o.name: data(o) for o in hs}; OD = {o.name: data(o) for o in others}
res = []
for a in hs:
    for b in others:
        r = pair(a, b, HD[a.name], OD[b.name])
        if r: res.append(('ОБСТАНОВКА', a.name, b.name) + r)
names = [o.name for o in hs]
for i, a in enumerate(names):
    for b in names[i + 1:]:
        r = pair(a, b, HD[a], HD[b])
        if r: res.append(('СВОИ', a, b) + r)
res.sort(key=lambda t: -t[4])
print('ПАР', len(res), '; глубина ≥ 2 мм:', sum(1 for t in res if t[4] >= 2.0))
for t in [r for r in res if r[0] == 'ОБСТАНОВКА'] + res[:5]: print('  %-10s %-40s × %-40s пересеч. %4d  глубина %6.1f мм' % t)
