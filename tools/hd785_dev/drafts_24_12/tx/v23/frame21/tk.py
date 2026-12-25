import bpy,os,time
import mlib; M=mlib.std_mats(); import hd785_tanks as T
c=bpy.data.collections.new("chassis"); bpy.context.scene.collection.children.link(c); t=time.time(); T._mount(c, M, "hr", "561-60-81361", "561-60-81610", "561-60-81320", "01010-81675", (16.0, 75.0, 48.0), "hydtank_r", "01010-82065"); bpy.context.view_layer.update()
import bmesh
for o in c.objects:
    b=bmesh.new(); b.from_mesh(o.data); print(o.name,'откр',sum(not e.is_manifold for e in b.edges),'масса',round(o.get('mass',0),2),[round(x,3) for x in o.dimensions]); b.free()
print('%.0f с'%(time.time()-t)); bpy.ops.wm.save_as_mainfile(filepath=os.environ["R"]+"/frame21/tk.blend",compress=True)
