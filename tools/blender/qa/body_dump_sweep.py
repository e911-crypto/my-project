"""Подъём кузова: кинематика и столкновения. Запуск: python3 body_dump_sweep.py <сцена.blend> [шаг, град]
Кузов (коллекция body) поворачивается вокруг оси шарнира PIV (ось x машины) от 0 до полного подъёма (48° к земле + наклон пола
11,5° = 59,5°). На каждом шаге:
  • длина цилиндра подъёма между пальцами (hd785_hoist.BOT — рама, верхний палец кузова) — должна быть в пределах L0…L0 + ходы;
  • вершины деталей кузова, попавшие внутрь деталей шасси (луч, чётность, 5 направлений, ≥ 4 из 5), и вершины шасси внутри
    оболочек кузова — по каждой замкнутой оболочке отдельно; цилиндры подъёма (T3130) и шины не проверяются (шина — не сетка BVH);
  • просвет хвоста над землёй и положение проушин стопорения относительно отверстий вилки рамы.
Вывод: таблица по углам и список пар с глубиной > 3 мм."""
import bpy, sys, os, math, random, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
args = [a for a in sys.argv if a.endswith('.blend')]
step = float(os.environ.get('STEP', '5'))
bpy.ops.wm.open_mainfile(filepath=args[-1])
PIV = (0.0, 2.88, -2.64); BOT = (1.2, 0.985, -0.32); TOP = (1.035, 2.465, -0.673); L0 = 1.530; STROKE = 2.085
FULL = 48.0 + math.degrees(math.atan2(3.88 - 2.60, 1.00 + 5.29))
LOCK_FRAME = (-2.83, 2.30)
def G(p): return Vector((p.x, p.z, -p.y))                       # Blender → машина (x, y, z)
def rot(p, th):                                                  # поворот точки машины вокруг оси шарнира: перед кузова вверх
    y, z = p[1] - PIV[1], p[2] - PIV[2]
    return Vector((p[0], PIV[1] + y * math.cos(th) + z * math.sin(th), PIV[2] - y * math.sin(th) + z * math.cos(th)))
body = [o for o in bpy.data.collections['body'].objects if o.type == 'MESH']
skip = os.environ.get('SKIP', r'^wheel_tire|T3130|ground')
import re
chas = [o for o in bpy.data.objects if o.type == 'MESH' and o.name not in {b.name for b in body} and not re.search(skip, o.name)]
DIRS = [Vector(d).normalized() for d in ((0.731, 0.412, 0.544), (-0.377, 0.823, 0.425), (0.291, -0.518, 0.804), (-0.642, -0.335, -0.690), (0.517, 0.683, -0.516))]
def inside(t, p):
    v = 0
    for d in DIRS:
        n = 0; q = p.copy()
        for _ in range(200):
            h = t.ray_cast(q, d)
            if h[0] is None: break
            n += 1; q = h[0] + d * 1e-5
        v += n % 2
    return v >= 4
def world_pts(o):
    return [G(o.matrix_world @ v.co) for v in o.data.vertices]
def shells(o):
    """Замкнутые оболочки детали: [(bvh в координатах машины, lo, hi, вершины)]"""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bm.verts.ensure_lookup_table()
    seen = set(); out = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; comp = []; seen.add(v.index)
        while st:
            a = st.pop(); comp.append(a)
            for e in a.link_edges:
                w = e.other_vert(a)
                if w.index not in seen: seen.add(w.index); st.append(w)
        if len(comp) < 4: continue
        idx = {u.index: i for i, u in enumerate(comp)}
        fs = list({f for u in comp for f in u.link_faces})
        P = [G(u.co) for u in comp]
        out.append((P, [[idx[u.index] for u in f.verts] for f in fs]))
    bm.free(); return out
random.seed(2)
# шасси: одно дерево на деталь (оболочки шасси не разделяем: детали шасси — отдельные объекты), точки — выборка вершин
CH = []
for o in chas:
    P = world_pts(o)
    if len(P) < 4: continue
    lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)])
    # только то, что может встретиться с кузовом: выше 1,2 м и в пределах хода
    if hi.y < 1.2: continue
    polys = [list(pl.vertices) for pl in o.data.polygons]
    CH.append((o.name, BVHTree.FromPolygons(P, polys), lo, hi, P if len(P) <= 400 else random.sample(P, 400)))
BS = []
for o in body:
    for P, F in shells(o):
        BS.append((o.name, P, F))
print('шасси: деталей %d; кузов: деталей %d, оболочек %d; полный подъём %.1f°' % (len(CH), len(body), len(BS), FULL))
angles = [0.0] + [a for a in [step * k for k in range(1, int(FULL // step) + 1)]] + [FULL]
worst = {}
for a in angles:
    th = math.radians(a)
    top = rot(TOP, th); L = (top - Vector(BOT)).length
    miny = 1e9; hits = 0
    for name, P, F in BS:
        Q = [rot(p, th) for p in P]
        lo = Vector([min(p[i] for p in Q) for i in range(3)]); hi = Vector([max(p[i] for p in Q) for i in range(3)])
        miny = min(miny, lo.y)
        tb = None
        for cn, ct, clo, chi, cp in CH:
            if any(lo[i] > chi[i] or clo[i] > hi[i] for i in range(3)): continue
            cnt = 0; dep = 0.0
            for p in (Q if len(Q) <= 300 else random.sample(Q, 300)):
                if any(p[i] < clo[i] or p[i] > chi[i] for i in range(3)): continue
                if inside(ct, p):
                    d = ct.find_nearest(p)[3]
                    if d > 0.003: cnt += 1; dep = max(dep, d)
            if tb is None: tb = BVHTree.FromPolygons(Q, F)
            for p in cp:
                if any(p[i] < lo[i] or p[i] > hi[i] for i in range(3)): continue
                if inside(tb, p):
                    d = tb.find_nearest(p)[3]
                    if d > 0.003: cnt += 1; dep = max(dep, d)
            if cnt:
                hits += 1; k = (name.split('.')[0], cn.split('.')[0])
                if k not in worst or dep > worst[k][0]: worst[k] = (dep, a, cnt)
    lk = rot((0.78, 2.749, -3.236), th)
    print('угол %5.1f°  цилиндр %.3f м (ход %.3f из %.3f)%s  низ кузова y %.3f м  пар с касанием %d  проушина стопорения (z %.3f; y %.3f)' % (
        a, L, L - L0, STROKE, '' if L0 - 1e-3 <= L <= L0 + STROKE + 1e-3 else '  ВНЕ ХОДА', miny, hits, lk.z, lk.y), flush=True)
print('отверстие вилки рамы под палец стопорения: (z %.3f; y %.3f)' % LOCK_FRAME)
for (b, c), (d, a, n) in sorted(worst.items(), key=lambda kv: -kv[1][0]):
    print('СТОЛКНОВЕНИЕ %6.1f мм при %5.1f°  %s  x  %s  (вершин %d)' % (d * 1000, a, b[:50], c[:50], n))
print('ПАР', len(worst))
