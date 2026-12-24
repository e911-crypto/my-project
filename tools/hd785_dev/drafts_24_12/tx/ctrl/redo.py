# redo.py blend рисунок(ы) код — заменить в готовом файле детали рисунков заново построенными
import bpy, sys, json, time
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); import mlib; M = mlib.std_mats(); import hd785_tx_ctrl as T
c = bpy.data.collections["tx_ctrl"]; n = 0
for o in list(c.objects):
    if any("F3300-0080" + f in o.name for f in sys.argv[2].split(",")): bpy.data.objects.remove(o); n += 1
for me in list(bpy.data.meshes):
    if me.users == 0: bpy.data.meshes.remove(me)
keep = [h for h in json.load(open("holes.json"))]; T.HOLES.clear(); n1 = len(c.objects); exec(sys.argv[3]); print("удалено", n, "построено", len(c.objects) - n1, "отверстий", len(T.HOLES), "было", len(keep))
import bmesh; bad = 0
for o in c.objects:
    b = bmesh.new(); b.from_mesh(o.data); k = sum(not e.is_manifold for e in b.edges); b.free(); bad += k > 0
    if k: print("ОТКРЫТО", o.name, k)
print("объектов", len(c.objects), "с открытыми краями", bad, "масса %.1f" % sum(o["mass"] for o in c.objects)); bpy.ops.wm.save_mainfile()
