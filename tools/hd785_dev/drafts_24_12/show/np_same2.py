import sys,bpy,numpy as np
from mathutils import Vector
from scipy.spatial import cKDTree
import hd785_front_support as FS
def W(o):
    a=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',a); return a.reshape(-1,3)@np.array(o.matrix_world.to_3x3()).T+np.array(o.matrix_world.translation)
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update()
sel=lambda: [o for o in bpy.data.objects if o.name.startswith('nameplate') or o.name.startswith('screw@04418-13060')]
old=sel(); ob=[(o.name,W(o),len(o.data.polygons),o.get('mass')) for o in old]; k=set(o.name for o in old)
c=bpy.data.collections.new('t'); bpy.context.scene.collection.children.link(c); FS.nameplate(c,{}); bpy.context.view_layer.update()
nw=[(o.name,W(o),len(o.data.polygons),o.get('mass')) for o in sel() if o.name not in k]
for n,a,p,m in nw:
    b=min((q for q in ob if q[0].split('@')[0]==n.split('@')[0]),key=lambda q:abs(q[1].mean(0)-a.mean(0)).sum())
    d=max(cKDTree(b[1]).query(a)[0].max(),cKDTree(a).query(b[1])[0].max()); print(n[:44],'вершин',len(b[1]),'->',len(a),'граней',b[2],'->',p,'наиб. отклонение %.5f мм'%(d*1e3),'масса',b[3],m)
