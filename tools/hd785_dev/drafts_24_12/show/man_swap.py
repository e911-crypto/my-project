# замена левого коллектора и установка шильдика: <сцена> <man_new.blend> <выход>
import sys,bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); vl=bpy.context.view_layer; vl.update()
def W(o):
    a=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',a); return a.reshape(-1,3)@np.array(o.matrix_world.to_3x3()).T+np.array(o.matrix_world.translation)
n0=len(bpy.data.objects); old=[o for o in bpy.data.objects if o.name.startswith('intake_manifold@6219-11-4310')]; assert len(old)==1; old=old[0]; mats=[m for m in old.data.materials]; a=W(old); cols=list(old.users_collection); props={k:old[k] for k in old.keys()}
with bpy.data.libraries.load(sys.argv[2]) as (s,d): d.objects=[n for n in s.objects if n.startswith('intake_manifold@6219') or n.startswith('engine_nameplate')]
new=d.objects; [cols[0].objects.link(o) for o in new]; vl.update()
nm=next(o for o in new if o.name.startswith('intake_manifold')); b=W(nm); d1=cKDTree(b).query(a)[0]; print('старый -> новый: вершин',len(a),len(b),'дальше 0,1 мм:',int((d1>1e-4).sum()),'макс %.2f мм'%(d1.max()*1e3),'мин/макс X',a.min(0).round(3),a.max(0).round(3))
nn=old.name; bpy.data.objects.remove(old); nm.name=nn; nm.data.materials.clear(); [nm.data.materials.append(m) for m in mats]
for k,v in props.items():
    if k!='mass': nm[k]=v
import hd785_ext_lib as XL
M={}; XL.mats(M)
mt={'engine_nameplate@':'ext_black','engine_nameplate_stripe':'ext_red','engine_nameplate_mark':'ext_plate_mark','engine_nameplate_screw':'ext_steel'}
for o in new:
    for k,m in mt.items():
        if o.name.startswith(k): o.data.materials.clear(); o.data.materials.append(M[m])
# пересечения новых деталей с соседями
dg=bpy.context.evaluated_depsgraph_get(); tr=[]
def tree(o):
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); t=BVHTree.FromBMesh(bm); bm.free(); return t
lo=np.min([W(o).min(0) for o in new],0); hi=np.max([W(o).max(0) for o in new],0); near=[]
for o in bpy.data.objects:
    if o.type!='MESH' or o in new or not len(o.data.vertices): continue
    c=np.array([(o.matrix_world@Vector(q))[:] for q in o.bound_box])
    if (c.min(0)<hi+.002).all() and (c.max(0)>lo-.002).all(): near.append(o)
pl=[(o,tree(o),W(o)) for o in new if 'nameplate' in o.name and 'mark' not in o.name]; pad=None
tm=tree(nm); f=0
for o in near:
    t=tree(o)
    for p,tp,_ in pl:
        r=tp.overlap(t); f+=len(r)>0
        if r: print('КАСАНИЕ',p.name[:36],'×',o.name[:50],len(r))
for p,tp,wp in pl:
    r=tp.overlap(tm); print(p.name[:40],'× коллектор, пар граней',len(r))
fr=[o for o in near]; w=pl[0][2]; best=[]
for o in fr:
    q=cKDTree(W(o)).query(w)[0].min(); best.append((q,o.name))
print('соседей',len(near),'касаний',f,'ближайшие:',[(round(q*1e3,1),n[:40]) for q,n in sorted(best)[:5]]); print('деталей',n0,'->',len(bpy.data.objects))
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[3])
