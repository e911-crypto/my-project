"""Заменить узел в собранной сцене показа объектами из стенда (без пересборки шасси).

  python3 replace_unit.py <show.blend> <unit.blend>

Из сцены удаляются объекты коллекции chassis с теми же обозначениями рисунков (третье поле имени «метка@номер@рисунок»), что у
объектов стенда, и объект с тем же именем; объекты стенда добавляются в chassis. Затем коллекция chassis (кроме баков — они в
part_28) заново сохраняется в assets_src/hd785_scene/part_18 / part_19.
"""
import bpy, sys, os, re
src, unit = sys.argv[-2:]
here = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.open_mainfile(filepath=src); bpy.context.preferences.filepaths.save_version = 0
C = bpy.data.collections["chassis"]
with bpy.data.libraries.load(unit, link=False) as (s_, d_):
    names = list(s_.objects)
base = lambda n: re.sub(r"\.\d{3}$", "", n)
figs = set(base(n).split("@")[2] for n in names if n.count("@") >= 2); plain = set(base(n) for n in names if n.count("@") < 2)
old = [o for o in C.objects if (o.name.count("@") >= 2 and base(o.name).split("@")[2] in figs) or base(o.name) in plain]
print("FIGS", sorted(figs)); print("REMOVE", len(old))
for o in old: bpy.data.objects.remove(o, do_unlink=True)
with bpy.data.libraries.load(unit, link=False) as (s_, d_):
    d_.objects = list(s_.objects)
n = 0
for o in d_.objects:
    if o is None or o.type != 'MESH': continue
    C.objects.link(o); o["coll"] = "chassis"; o["hide"] = False; n += 1
print("ADD", n)
bpy.ops.wm.save_as_mainfile(filepath=src); print("SAVED", src)
outdir = os.path.join(here, "..", "..", "..", "assets_src", "hd785_scene")
L = sorted([o for o in C.objects if o.type == 'MESH' and not o.name.startswith(("fueltank", "hydtank"))], key=lambda o: o.name)
h = len(L) // 2
for k, part in ((18, L[:h]), (19, L[h:])):
    p = os.path.join(outdir, "part_%d_chassis.blend" % k); bpy.data.libraries.write(p, set(part), compress=True)
    print("PART", k, len(part), "%.1f MB" % (os.path.getsize(p) / 1048576))
print("DONE")
