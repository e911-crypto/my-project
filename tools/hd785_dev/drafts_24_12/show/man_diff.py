import sys,bpy,numpy as np
from scipy.spatial import cKDTree
def W(o):
    a=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',a); return a.reshape(-1,3)@np.array(o.matrix_world.to_3x3()).T+np.array(o.matrix_world.translation)
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update()
A=[(o.name,W(o)) for o in bpy.data.objects if o.type=='MESH' and len(o.data.vertices)]
with bpy.data.libraries.load(sys.argv[2]) as (s,d): d.objects=list(s.objects)
for o in d.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update(); c=np.array([a.mean(0) for _,a in A]); t=cKDTree(c); bad=0
for o in d.objects:
    if 'nameplate' in o.name: continue
    b=W(o); k=[i for i,(n,_) in enumerate(A) if n.split('@')[:2]==o.name.split('.')[0].split('@')[:2]]
    if not k: print('НЕТ в сцене',o.name); continue
    i=min(k,key=lambda i:np.linalg.norm(c[i]-b.mean(0))); m=np.linalg.norm(c[i]-b.mean(0))*1e3
    if m>0.3: bad+=1; print('%-52s сдвиг %.1f мм'%(o.name[:52],m),(b.mean(0)-c[i]).round(4))
print('деталей',len(d.objects),'сдвинуто',bad)
