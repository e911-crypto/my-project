import bpy, os, numpy as np
from mathutils import Vector
import mlib, hd785_engine_pose as EP, hd785_mounts as MT
R=os.environ["R"]; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene.collection
def app(f,name,T=None):
    with bpy.data.libraries.load(f,link=False) as (a,b): b.objects=list(a.objects)
    c=bpy.data.collections.new(name); sc.children.link(c)
    for o in b.objects:
        if o and o.type=="MESH": c.objects.link(o)
    bpy.context.view_layer.update()
    if T is not None:
        for o in c.objects: o.matrix_world=T@o.matrix_world
        bpy.context.view_layer.update()
    print(name,len(c.objects),flush=True); return c
f=app(R+"/frame_b12/frame_v3.blend","frame"); e=app(R+"/sim/st/eng_ad.blend","eng",EP.matrix())
m=bpy.data.collections.new("mnt"); sc.children.link(m); MT.build_engine_mounts(m,mlib.std_mats()); print("mnt",len(m.objects))
F=np.array([o.matrix_world@Vector(q) for o in f.objects for q in o.bound_box]); far=[]
E=[o for o in e.objects]; B=np.array([[o.matrix_world@Vector(q) for q in o.bound_box] for o in E]); print("рама",F.min(0).round(2),F.max(0).round(2),"ДВС",B.reshape(-1,3).min(0).round(2),B.reshape(-1,3).max(0).round(2))
far=[o for o,b in zip(E,B) if b[:,2].min()>1.95 or (np.abs(b[:,0]).max()<0.40 and b[:,2].min()>1.35)]; print("убрано далёких",len(far)); bpy.data.batch_remove(far); bpy.data.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/mnt/ef.blend",compress=False)
