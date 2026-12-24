# соседи труб фильтров из полной сцены v18 (без бака): габарит трасс + 60 мм; один раз
import bpy,os,re,time
import numpy as np
t=time.time(); R=os.environ["R"]
with bpy.data.libraries.load(R+"/tx/dv/tk_prev.blend") as (a,b): names={re.sub(r"\.\d+$","",n) for n in a.objects}
bpy.ops.wm.open_mainfile(filepath=R+"/show/show_v18.blend"); print("открыт %.0f с"%(time.time()-t),flush=True)
bpy.context.view_layer.update(); lo,hi=np.array([.55,-1.27,.85]),np.array([1.66,-.15,1.96]); keep=[];old=0; cols={}
for o in bpy.data.objects:
    if o.type!="MESH" or not o.data.vertices or o.hide_render: continue
    m=np.array(o.matrix_world); q=np.array([v[:] for v in o.bound_box])@m[:3,:3].T+m[:3,3]
    if (q.max(0)>lo).all() and (q.min(0)<hi).all():
        if re.sub(r"\.\d+$","",o.name) in names: old+=1; continue
        keep.append(o); c=o.users_collection[0].name; cols[c]=cols.get(c,0)+1
near=bpy.data.collections.new("near"); W={o.name:o.matrix_world.copy() for o in keep}
for o in keep: o["unit"]=o.users_collection[0].name; near.objects.link(o)
for o in keep: o.parent=None; o.matrix_world=W[o.name]
bpy.data.libraries.write(R+"/tx/hcp/near.blend",{near},fake_user=True,compress=False); print("рядом",len(keep),"прежний бак",old,cols,"%.0f с"%(time.time()-t))
