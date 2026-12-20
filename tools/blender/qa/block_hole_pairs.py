"""Попарная проверка заготовок отверстий блока цилиндров до булевой операции (20.12.2026).
Перехватывает _solid_cyl / _boolean модуля hd785_block, собирает все цилиндры шага «отверстия» и печатает пары, у которых
оси сближаются меньше суммы радиусов (OVERLAP). Такие пары с торцами в одной плоскости ломали EXACT-булево (пустой блок).
Запуск: PYTHONPATH=<bpy>:<mp>:<sk> NORENDER=1 python3 tools/blender/qa/block_hole_pairs.py
"""
import sys, os, traceback
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE); os.chdir(HERE)
import bpy, bmesh
from mathutils import Vector
from mlib import *
import hd785_block as HB
REC = []
oc = HB._solid_cyl
def rec(bm, p, a, r, L, n=16):
    REC.append((Vector(p), Vector(a).normalized(), r, L)); return oc(bm, p, a, r, L, n)
HB._solid_cyl = rec
class Done(Exception): pass
ob = HB._boolean
def segdist(p1, d1, p2, d2):
    # отрезки p1..p1+d1, p2..p2+d2 — ближайшее расстояние перебором
    best = 9
    for i in range(21):
        a = p1 + d1 * (i / 20)
        for j in range(21):
            b = p2 + d2 * (j / 20); best = min(best, (a - b).length)
    return best
def dbg(o, bm, op="DIFFERENCE"):
    ln = traceback.extract_stack()[-2].lineno
    src = traceback.extract_stack()[-2].line
    if 'holes' not in ''.join(l.line or '' for l in traceback.extract_stack()[-3:-1]) and ln != HOLE_LN:
        REC.clear(); return ob(o, bm, op)
    H = list(REC); print('HOLES', len(H), flush=True)
    for i in range(len(H)):
        for j in range(i + 1, len(H)):
            p1, a1, r1, L1 = H[i]; p2, a2, r2, L2 = H[j]
            if (p1 - p2).length > L1 + L2 + r1 + r2: continue
            d = segdist(p1, a1 * L1, p2, a2 * L2)
            if d < r1 + r2 + 0.0005:
                print(f'OVERLAP {i} {j}: p1 {tuple(round(c,4) for c in p1)} a1 {tuple(round(c,2) for c in a1)} r1 {r1:.4f} | p2 {tuple(round(c,4) for c in p2)} a2 {tuple(round(c,2) for c in a2)} r2 {r2:.4f} | d {d:.4f}', flush=True)
    raise Done()
import inspect
src = inspect.getsource(HB._casting).splitlines(); off = inspect.getsourcelines(HB._casting)[1]
HOLE_LN = [off + k + 1 for k, l in enumerate(src) if 'L + 0.002, 16)' in l][0]
print('HOLE_LN', HOLE_LN)
HB._boolean = dbg
reset(); M = std_mats(); c = collection("blk")
try: HB.build_block(c, M)
except Done: pass
