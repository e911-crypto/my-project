"""Пересечения рамы (hd785_frame.build_frame + кронштейн/палец цилиндра подъёма) со всеми деталями шасси.
Выполняется начало tools/blender/hd785.py до блока «КУЗОВ» (шасси C), метод — lights_overlap.analyze (BVH + точное
пересечение треугольников + глубина по чётности лучей)."""
import sys, os, json, time
HB = '/home/user/my-project/tools/blender'
SCR = '/tmp/claude-0/s/704453742176/scratchpad'
OUT = os.path.join(SCR, 'frame', 'fc_out'); os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, HB); sys.path.insert(0, SCR)
sys.argv = [os.path.join(HB, 'hd785.py'), '--', OUT]
import bpy  # noqa
import hd785_frame as HF
import lights_overlap as LO
REC = {}
_orig = HF.build_frame
def _rec(coll, M):
    before = set(o.as_pointer() for o in coll.objects)
    r = _orig(coll, M)
    REC['frame'] = [o for o in coll.objects if o.as_pointer() not in before]
    return r
HF.build_frame = _rec
src_path = os.path.join(HB, 'hd785.py'); src = open(src_path, encoding='utf-8').read()
cut = src.index('# =============================== КУЗОВ')
ns = {'__name__': '__main__', '__file__': src_path}
t0 = time.time(); exec(compile(src[:cut], src_path, 'exec'), ns); print('chassis sec', round(time.time() - t0, 1), flush=True)
C = ns['C']
fr = [o for o in REC['frame'] if o.type == 'MESH'] + [o for o in C.objects if o.name.startswith(('frame_hoist_bracket', 'frame_hoist_pin'))]
fp = set(o.as_pointer() for o in fr)
others = [o for o in C.objects if o.type == 'MESH' and o.as_pointer() not in fp]
print('frame objs', len(fr), 'others', len(others), flush=True)
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def data(o):
    V, T, _ = LO.mesh_tris([o]); return V, T, BVHTree.FromPolygons([tuple(v) for v in V], [tuple(t) for t in T], all_triangles=True)
def bb(V): return V.min(0), V.max(0)
FD = {o.name: data(o) for o in fr}
OD = {}
pairs = []
for o in others:
    V = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices]) if len(o.data.vertices) else None
    if V is None: continue
    lo, hi = V.min(0), V.max(0)
    for fn, (FV, FT, ftree) in FD.items():
        flo, fhi = FV.min(0), FV.max(0)
        if (hi < flo - 1e-4).any() or (lo > fhi + 1e-4).any(): continue
        if o.name not in OD: OD[o.name] = data(o)
        CV, CT, ctree = OD[o.name]
        cand = ftree.overlap(ctree)
        if not cand: continue
        P = np.array(cand, dtype=np.int64); a, b = P[:, 0], P[:, 1]
        A, Bt = FV[FT[a]], CV[CT[b]]
        hit = np.zeros(len(P), dtype=bool)
        for k in range(3):
            hit |= LO.seg_hits(A[:, k], A[:, (k + 1) % 3], Bt[:, 0], Bt[:, 1], Bt[:, 2])
            hit |= LO.seg_hits(Bt[:, k], Bt[:, (k + 1) % 3], A[:, 0], A[:, 1], A[:, 2])
        H = np.where(hit)[0]
        if not len(H): continue
        d = 0.0
        for vi in set(int(v) for h in H for v in FT[a[h]]):
            p = FV[vi]
            if LO.inside(ctree, p): d = max(d, ctree.find_nearest(tuple(p))[3])
        for vj in set(int(v) for h in H for v in CT[b[h]]):
            p = CV[vj]
            if LO.inside(ftree, p): d = max(d, ftree.find_nearest(tuple(p))[3])
        c = A[H].reshape(-1, 3).mean(0)
        pairs.append((fn, o.name, int(len(H)), round(d * 1000, 1), [round(float(c[0]), 2), round(float(c[2]), 2), round(float(-c[1]), 2)]))
pairs.sort(key=lambda t: -t[3])
json.dump(pairs, open(os.path.join(SCR, 'frame', 'frame_chassis_pairs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('ПАР С ПЕРЕСЕЧЕНИЕМ', len(pairs), '; глубина ≥ 2 мм:', sum(1 for t in pairs if t[3] >= 2.0), flush=True)
for t in pairs[:80]: print('  %-42s × %-42s пересеч. %4d  глубина %6.1f мм  около (x %.2f y %.2f z %.2f)' % (t[0][:42], t[1][:42], t[2], t[3], *t[4]))
