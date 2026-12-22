"""Заменить узлы сцены по номерам рисунков (22.12.2026): python3 swap_units.py <out.blend> <show.blend> <unit1.blend[:коллекция]> …
Деталь зовётся «метка@номер@рисунок». Из коллекции сцены убираются все детали с теми рисунками, что есть в файле узла (и детали без рисунка с теми же
именами), затем добавляются детали узла. Печатает по каждому рисунку: было → стало. KEEP=regex — имена, которые в сцене не трогать; ONLYFIG=regex — только
эти рисунки; WHOLE=кол1,кол2 — коллекции, которые заменяются целиком. Масса и число деталей до / после — в журнале."""
import collections, os, re, sys, time
import bpy
t0 = time.time(); out, show = sys.argv[1:3]; units = sys.argv[3:]
bpy.ops.wm.open_mainfile(filepath=show); bpy.context.preferences.filepaths.save_version = 0
keep = re.compile(os.environ.get("KEEP", "^$")); only = re.compile(os.environ.get("ONLYFIG", "")); whole = set(filter(None, os.environ.get("WHOLE", "").split(",")))
fig = lambda n: (re.sub(r"\.\d{3}$", "", n).split("@") + ["", ""])[2]; base = lambda n: re.sub(r"\.\d{3}$", "", n)
for u in units:
    f, _, cn = u.partition(":")
    with bpy.data.libraries.load(f, link=False) as (s, d): d.objects = list(s.objects)
    new = [o for o in d.objects if o and o.type == "MESH" and len(o.data.polygons)]; rest = [o for o in d.objects if o and o not in new]
    by = collections.defaultdict(list)
    for o in new: by[cn or o.get("coll") or "chassis"].append(o)
    for c, L in by.items():
        C = bpy.data.collections.get(c)
        if C is None: C = bpy.data.collections.new(c); bpy.context.scene.collection.children.link(C)
        L = [o for o in L if only.search(fig(o.name))]; F = {fig(o.name) for o in L} - {""}; N0 = {base(o.name) for o in L if not fig(o.name)}
        old = [o for o in C.objects if o.type == "MESH" and not keep.search(o.name) and (c in whole or fig(o.name) in F or (not fig(o.name) and base(o.name) in N0))]
        a, b = collections.Counter(fig(o.name) for o in old), collections.Counter(fig(o.name) for o in L); ma, mb = (sum(float(o.get("mass", 0.0)) for o in q) for q in (old, L))
        print("%s ← %s: деталей %d → %d, масса %.0f → %.0f кг" % (c, os.path.basename(f), len(old), len(L), ma, mb), flush=True)
        for k in sorted(set(a) | set(b)):
            if a[k] != b[k]: print("    %-26s %d → %d" % (k or "без рисунка", a[k], b[k]))
        bpy.data.batch_remove(old)
        for o in L: C.objects.link(o); o["coll"] = c; o["hide"] = False
    bpy.data.batch_remove([o for o in bpy.data.objects if not o.users_collection] + rest)
bpy.data.batch_remove([m for m in bpy.data.meshes if m.users == 0]); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out)); print("SAVED %.0f с" % (time.time() - t0))
