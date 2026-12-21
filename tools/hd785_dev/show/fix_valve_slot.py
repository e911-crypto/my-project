"""Окно под вентиль (21.12.2026, IMG_2623): пересобрать ободы (фланец с окном) всех колёс и сетки передних ступиц в сцене.
  python3 fix_valve_slot.py <show.blend>
Меняются только сетки: объекты, имена, свойства, места остаются. Части сцены с ободами и ступицами переписываются."""
import bpy, os, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "..", "blender")); sys.path.insert(0, os.path.join(here, "..", "engine"))
src = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src); bpy.context.preferences.filepaths.save_version = 0
from mlib import std_mats
import hd785_wheel as HW
import hd785_front_brakes as HFB
M = std_mats()
tmp = bpy.data.collections.new("tmp_fix"); bpy.context.scene.collection.children.link(tmp)
changed = set()


def swap(old_me, new_me):
    n = 0
    for o in bpy.data.objects:
        if o.type == "MESH" and o.data is old_me:
            o.data = new_me; changed.add(o.name); n += 1
    return n


for kind, cn in (("front", "wheel_front"), ("rear", "wheel_outer"), ("inner", "wheel_inner")):
    rim = [o for o in bpy.data.collections[cn].objects if o.name.startswith("wheel_rim@")]
    assert len(rim) == 1, (cn, [o.name for o in rim])
    xt, xb = (HW.XT, HW.XB) if kind != "rear" else (-HW.XB, -HW.XT)
    before = set(tmp.objects)
    HW._rim_assy(tmp, M, -1 if kind == "inner" else 1, xt, xb, kind != "front")
    new = [o for o in tmp.objects if o not in before and o.name.startswith("wheel_rim@")]
    assert len(new) == 1, [o.name for o in new]
    v0, v1 = len(rim[0].data.vertices), len(new[0].data.vertices)
    n = swap(rim[0].data, new[0].data)
    rim[0]["mass"] = new[0]["mass"]
    print("RIM %-12s вершин %d → %d, деталей с этой сеткой %d" % (kind, v0, v1, n))
for s, cn in ((+1, "front_brakes_L"), (-1, "front_brakes_R")):
    hub = [o for o in bpy.data.collections[cn].objects if o.name.startswith("ступица@561-27-71212")]
    assert len(hub) == 1, (cn, [o.name for o in hub])
    o_new = HFB.hub_holed(tmp, s, M["yellow"])
    v0 = len(hub[0].data.vertices)
    n = swap(hub[0].data, o_new.data)
    print("HUB %s вершин %d → %d, деталей %d" % (cn, v0, len(o_new.data.vertices), n))
for o in list(tmp.objects):
    me = o.data; bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)
bpy.data.collections.remove(tmp)
for me in [m for m in bpy.data.meshes if m.users == 0]:
    bpy.data.meshes.remove(me)
bpy.ops.wm.save_as_mainfile(filepath=src); print("SAVED", src)
outdir = os.path.join(here, "..", "..", "..", "assets_src", "hd785_scene")
for pf in sorted(f for f in os.listdir(outdir) if f.endswith(".blend")):
    path = os.path.join(outdir, pf)
    with bpy.data.libraries.load(path) as (df, dt):
        names = list(df.objects)
    if changed & set(names):
        objs = [bpy.data.objects[n] for n in names if n in bpy.data.objects]
        assert len(objs) == len(names), "%s: в сцене %d из %d" % (pf, len(objs), len(names))
        bpy.data.libraries.write(path, set(objs), compress=True)
        print("PART", pf, len(objs))
print("DONE")
