"""Проверка пересечений точками (без булевых операций, мало памяти): вершины деталей PREFIX проверяются на попадание внутрь
соседних деталей (луч, чётность пересечений, 3 направления — большинство) и наоборот. Вывод: пары с числом вершин внутри и наибольшей
глубиной (мм). Запуск: BLEND=… PREFIX=thermo_,wp_tube14 [SKIP=regex] [DEPTH=0.3] [COLL=коллекция] [VS=коллекции] python3 inside_pts.py
COLL — проверять только детали этой коллекции (новый узел в собранной сцене: PREFIX="" и COLL=front_support).
Глубина ≤ высоты профиля резьбы (≈ 0,6 шага) у пары «болт × резьбовое отверстие» — посадка."""
import bpy, os, re, random
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"])
pref = tuple(os.environ["PREFIX"].split(",")); skip = os.environ.get("SKIP"); dmin = float(os.environ.get("DEPTH", "0.3")) / 1000.0
objs = [o for o in bpy.data.objects if o.type == 'MESH' and not (skip and re.search(skip, o.name))]
dg = bpy.context.evaluated_depsgraph_get()
def box(o):
    P = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])
BB = {o.name: box(o) for o in objs}; T = {}
def tree(o):
    """Дерево в МИРОВЫХ осях (20.12.2026: BVHTree.FromObject строит дерево в осях детали — у деталей двигателя со своей матрицей
    точки в мировых осях давали ложное «не пересекается»)."""
    if o.name not in T:
        me = o.evaluated_get(dg).to_mesh(); mw = o.matrix_world
        T[o.name] = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
        o.evaluated_get(dg).to_mesh_clear()
    return T[o.name]
# 5 направлений общего положения: лучи вдоль осей скользят по граням сеток из поля расстояний и дают ложные «внутри» (19.12.2026:
# фланец термостата «в корпусе на 5,2 мм» при значении поля +3 мм). Точка внутри — если так показали не меньше 4 лучей из 5.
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
def pts(o, n=int(os.environ.get('NPTS', '1500'))):
    V = [o.matrix_world @ v.co for v in o.data.vertices]
    random.seed(1); return V if len(V) <= n else random.sample(V, n)
res = []
coll = os.environ.get("COLL")
vs = os.environ.get("VS")          # VS=chassis,blk — сверять детали COLL только с деталями этих коллекций (узел, уже проверенный на стенде)
isg = lambda o: o.name.startswith(pref) and (not coll or any(c.name == coll for c in o.users_collection))
tg = [o for o in objs if isg(o)]
for a in tg:
    la, ha = BB[a.name]
    for b in objs:
        if b is a or (isg(b) and b.name < a.name): continue
        if vs and not any(c.name in vs.split(",") for c in b.users_collection): continue
        lb, hb = BB[b.name]
        if any(la[i] > hb[i] or lb[i] > ha[i] for i in range(3)): continue
        worst = 0.0; cnt = 0
        for src, dst in ((a, b), (b, a)):
            t = tree(dst); lo, hi = BB[dst.name]
            for p in pts(src):
                if any(p[i] < lo[i] or p[i] > hi[i] for i in range(3)): continue
                if inside(t, p):
                    d = t.find_nearest(p)[3]
                    if d > dmin: cnt += 1; worst = max(worst, d)
        if cnt:
            res.append((worst, cnt, a.name, b.name)); print("in %6.2f мм  %5d верш.  %s  x  %s" % (worst * 1000, cnt, a.name[:58], b.name[:58]), flush=True)
for w, c, a, b in sorted(res, reverse=True):
    print("IN %6.2f мм  %5d верш.  %s  x  %s" % (w * 1000, c, a[:58], b[:58]))
print("PAIRS", len(res))
