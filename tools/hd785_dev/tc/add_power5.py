import bpy, sys
sys.path.insert(0, '/home/user/my-project/tools/blender')
src, out = sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=src)
# рама заново
ch = bpy.data.collections["chassis"]
for o in list(ch.objects):
    if o.name.startswith("frame_weldment"): bpy.data.objects.remove(o, do_unlink=True)
from mlib import std_mats, collection
M = std_mats()
import hd785_frame as HF
tmp = collection("tmpframe"); HF.build_frame(tmp, M)
for o in list(tmp.objects):
    if o.name.startswith("frame_weldment"): tmp.objects.unlink(o); ch.objects.link(o)
    else: bpy.data.objects.remove(o, do_unlink=True)
for cn in ('power_tx','power_shafts'):
    if cn not in bpy.data.collections:
        c = bpy.data.collections.new(cn); bpy.context.scene.collection.children.link(c)
    for o in list(bpy.data.collections[cn].objects): bpy.data.objects.remove(o, do_unlink=True)
import hd785_transmission as HTX
tx = bpy.data.collections['power_tx']
HTX.build_transmission(tx, M)
T = HTX.unit_matrix()
for o in tx.objects:
    if o.type == 'MESH': o.matrix_world = T @ o.matrix_world
import hd785_shafts as HS
res = HS.build_shafts(bpy.data.collections['power_shafts'], M, verbose=False)
print("MASS F %.1f R %.1f" % (res["mass_front"], res["mass_rear"]))
m = sum(o.get("mass",0) for o in tx.objects if o.type=='MESH')
print("TXMASS %.0f N %d" % (m, len([o for o in tx.objects if o.type=='MESH'])))
for c in list(bpy.data.collections):
    if c.name.startswith('tmpframe') and not c.objects: bpy.data.collections.remove(c)
bpy.ops.wm.save_as_mainfile(filepath=out); print("SAVED")
