import bpy,time,sys,os
bpy.ops.wm.read_factory_settings(use_empty=True)
import mlib; M=mlib.std_mats()
import hd785_tx_ctrl as T, bmesh, numpy as np
c=bpy.data.collections.new("tx_ctrl"); bpy.context.scene.collection.children.link(c)
t=time.time(); exec(sys.argv[1]); bpy.context.view_layer.update()
seen={}
for o in c.objects:
    me=o.data; w=np.array([(o.matrix_world@v.co)[:] for v in me.vertices][::max(1,len(me.vertices)//4000)])*1e3
    if me.name not in seen:
        bm=bmesh.new(); bm.from_mesh(me); seen[me.name]=sum(not e.is_manifold for e in bm.edges); bm.free()
        if seen[me.name] or "-v" in sys.argv: print("%-28s %-34s open %d V %6d m %.3f  u %.0f…%.0f v %.0f…%.0f w %.0f…%.0f"%(o.name.split("@")[0],o.name.split("@")[1],seen[me.name],len(me.vertices),o["mass"],w[:,0].min(),w[:,0].max(),w[:,2].min(),w[:,2].max(),-w[:,1].max(),-w[:,1].min()))
print("ИТОГ объектов %d сеток %d открытых %d масса %.1f t %.0f"%(len(c.objects),len(seen),sum(map(bool,seen.values())),sum(o["mass"] for o in c.objects),time.time()-t))
if len(sys.argv)>2 and sys.argv[2].endswith(".blend"): bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2])
