"""Заменить узлы сцены по номерам рисунков (22.12.2026): python3 swap_units.py <out.blend> <show.blend> <unit1.blend[:коллекция]> …
Деталь зовётся «метка@номер@рисунок». Из коллекции сцены убираются все детали с теми рисунками, что есть в файле узла (и детали без рисунка с теми же
именами), затем добавляются детали узла. Печатает по каждому рисунку: было → стало. KEEP=regex — имена, которые в сцене не трогать; ONLYFIG=regex — только
эти рисунки; RENAME=старое=новое,… — имя детали при установке; WHOLE=кол1,кол2 — коллекции, которые заменяются целиком; PART=рис1,рис2 — рисунки, которые узел несёт не целиком; DROPALL=regex — убрать во всех группах; DROP=regex — имена, которые убрать дополнительно. Масса и число деталей до / после — в журнале."""
import collections, os, re, sys, time
import bpy
from mathutils import Vector
t0 = time.time(); out, show = sys.argv[1:3]; units = sys.argv[3:]
bpy.ops.wm.open_mainfile(filepath=show); bpy.context.preferences.filepaths.save_version = 0
keep = re.compile(os.environ.get("KEEP", "^$")); only = re.compile(os.environ.get("ONLYFIG", "")); whole = set(filter(None, os.environ.get("WHOLE", "").split(",")))
fig = lambda n: (re.sub(r"\.\d{3}$", "", n).split("@") + ["", ""])[2]; base = lambda n: re.sub(r"\.\d{3}$", "", n)
drop = re.compile(os.environ.get("DROP", "^$"))                                      # имена, которые убрать из затронутых коллекций дополнительно (детали без рисунка: прежняя сварная рама)
SCENE = {c.name for c in bpy.data.collections}; ren = dict(p.split("=") for p in filter(None, os.environ.get("RENAME", "").split(",")))
by = collections.defaultdict(list); src = collections.defaultdict(list); rest = []
for u in units:                                                                       # сначала читаются ВСЕ узлы: у рамы и рулевого общий рисунок J3100-118001, поочерёдная замена стирала бы только что поставленное
    f, _, cn = u.partition(":")
    with bpy.data.libraries.load(f, link=False) as (s, d): d.objects = list(s.objects); names = list(s.collections); d.collections = list(names)
    incol = {o: k for c, k in zip(d.collections, names) if c is not None for o in c.objects if k in SCENE}; bpy.data.batch_remove([c for c in d.collections if c is not None]); n = 0        # группа: указанная, свойство coll, группа файла узла (если такая есть в сцене), chassis
    for o in d.objects:
        if o is None: continue
        if o.type == "MESH" and len(o.data.polygons) and only.search(fig(o.name)) and not re.match(r"Cube(\.\d+)?$", o.name): c = cn or o.get("coll") or incol.get(o) or "chassis"; o.name = ren.get(o.name, o.name); by[c].append(o); n += 1; src[c].append(os.path.basename(f)) if os.path.basename(f) not in src[c] else None
        else: rest.append(o)
    print("прочитан %s: %d деталей" % (os.path.basename(f), n), flush=True)
bpy.context.view_layer.update(); part = set(filter(None, os.environ.get("PART", "").split(",")))
for o in [o for L in by.values() for o in L]: bpy.context.scene.collection.objects.link(o)      # чтобы matrix_world стала настоящей
bpy.context.view_layer.update()
for o in [o for L in by.values() for o in L]: bpy.context.scene.collection.objects.unlink(o)
dropall = re.compile(os.environ.get("DROPALL", "^$")); dead = [o for o in bpy.data.objects if o.users_collection and dropall.search(o.name)]   # DROPALL — имена, которые убрать во всех группах
print("DROPALL:", len(dead), sorted({base(o.name) for o in dead})); bpy.data.batch_remove(dead)
fresh = {o for L in by.values() for o in L}
for c, L in by.items():
    C = bpy.data.collections.get(c)
    if C is None: C = bpy.data.collections.new(c); bpy.context.scene.collection.children.link(C)
    F = {fig(o.name) for o in L} - {""}; N0 = {base(o.name) for o in L if not fig(o.name)}
    old = [o for o in C.objects if o.type == "MESH" and o not in fresh and not keep.search(o.name) and (c in whole or drop.search(o.name) or fig(o.name) in F or (not fig(o.name) and base(o.name) in N0))]
    if part:                                                                            # PART: узел несёт только часть рисунка — убираются лишь детали с тем же именем, ближайшие к новым (остальные строит другой модуль)
        from scipy.optimize import linear_sum_assignment
        import numpy as np
        def cen(o): v = np.array([(o.matrix_world @ Vector(q))[:] for q in o.bound_box]); return (v.min(0) + v.max(0)) / 2
        P0 = [o for o in old if fig(o.name) in part]; take = set()
        for n in {base(o.name) for o in L if fig(o.name) in part}:
            A = [o for o in P0 if base(o.name) == n]; B = [o for o in L if base(o.name) == n]
            if not A: continue
            D = np.linalg.norm(np.array([cen(o) for o in A])[:, None] - np.array([cen(o) for o in B])[None], axis=2); i, j = linear_sum_assignment(D); take |= {A[k] for k in i}
            if D[i, j].max() > 0.09: print("    PART %s: сдвиг до %.0f мм" % (n, D[i, j].max() * 1000))
        old = [o for o in old if fig(o.name) not in part or o in take]
    a, b = collections.Counter(fig(o.name) for o in old), collections.Counter(fig(o.name) for o in L); ma, mb = (sum(float(o.get("mass", 0.0)) for o in q) for q in (old, L))
    print("%s ← %s: деталей %d → %d, масса %.0f → %.0f кг" % (c, ", ".join(src[c]), len(old), len(L), ma, mb), flush=True)
    for k in sorted(set(a) | set(b)):
        if a[k] != b[k]: print("    %-26s %d → %d" % (k or "без рисунка", a[k], b[k]))
    bpy.data.batch_remove(old)
    for o in L: C.objects.link(o); o["coll"] = c; o["hide"] = False
for o in fresh:                                                                         # имя без «.001»: прежняя деталь уже удалена
    if "@" not in o.name and re.search(r"\.\d{3}$", o.name) and base(o.name) not in bpy.data.objects: o.name = base(o.name)
bpy.data.batch_remove([o for o in bpy.data.objects if not o.users_collection] + rest)
if os.environ.get("PATCH"):                                                               # PATCH=модуль — правка рамы тем же проходом: модуль.patch(модуль.frame())
    import importlib; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); P_ = importlib.import_module(os.environ["PATCH"]); P_.patch(P_.frame())
bpy.context.view_layer.update(); low = [o.name for o in bpy.data.objects if o.type == "MESH" and min((o.matrix_world @ Vector(q)).z for q in o.bound_box) < -0.05]
print("деталей в сцене %d, ниже земли %d %s" % (sum(o.type == "MESH" for o in bpy.data.objects), len(low), low[:5]), flush=True)
bpy.data.batch_remove([m for m in bpy.data.meshes if m.users == 0]); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out), compress=True); print("SAVED %.0f с" % (time.time() - t0))
