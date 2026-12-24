import bpy,os,bmesh,sys
from mathutils.bvhtree import BVHTree
import numpy as np
R=os.environ["R"]; f,A,Bs=sys.argv[1],sys.argv[2],sys.argv[3:]
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(f) as (a,d): d.objects=[n for n in a.objects if n.startswith(tuple([A]+Bs))]
for o in d.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
def T(o):
    b=bmesh.new(); b.from_mesh(o.data); b.transform(o.matrix_world); bmesh.ops.triangulate(b,faces=b.faces[:]); t=BVHTree.FromBMesh(b); c=np.array([q.calc_center_median()[:] for q in b.faces]); b.free(); return t,c
h=[o for o in d.objects if o.name.startswith(A)][0]; th,ch=T(h)
for o in d.objects:
    if o is h: continue
    t,c=T(o); p=th.overlap(t)
    if p: q=c[[k for _,k in p]]*1e3; print(o.name[:52],len(p),"x",q[:,0].min().round(1),q[:,0].max().round(1),"Y",q[:,1].min().round(1),q[:,1].max().round(1),"Z",q[:,2].min().round(1),q[:,2].max().round(1))
