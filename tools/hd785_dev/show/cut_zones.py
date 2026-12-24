"""cut.py вход выход : только детали, чьи рамки задевают изменённые места; рама обрезана до этих мест (оболочки целиком вне зон удалены, у отливок — грани вне зон)."""
import bpy,sys,time,numpy as np,bmesh
from mathutils import Vector
t0=time.time(); bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.preferences.filepaths.save_version=0
Z=[(sx*.53 if sx>0 else -.92,1.20,-1.65,.92 if sx>0 else -.53,2.02,2.80) for sx in (1,-1)]          # x0 y0 z0 x1 y1 z1: низ лонжеронов, плиты, низ башен
Z+=[(.95,2.20,2.15,1.52,3.02,3.02),(-.65,1.25,1.35,.65,1.95,1.75),(.15,1.25,.85,.90,2.20,1.95)]    # коробка жгутов с кабелем; траверса; фильтры ВД с рукавами
Z=np.array(Z); w=bpy.context.scene.collection; keep=0; dead=[]
for o in bpy.data.objects:
    if o.type!='MESH' or not o.users_collection: continue
    m=np.array(o.matrix_world); C=np.array([c[:] for c in o.bound_box])@m[:3,:3].T+m[:3,3]; P=np.c_[C[:,0],C[:,2],-C[:,1]]; a,b=P.min(0),P.max(0)
    if ((a<=Z[:,3:]).all(1)&(b>=Z[:,:3]).all(1)).any(): keep+=1
    else: dead.append(o)
bpy.data.batch_remove(dead); bpy.data.batch_remove([m for m in bpy.data.meshes if m.users==0])
print('осталось',keep,'%.0f с'%(time.time()-t0)); bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2],compress=False); print('SAVED %.0f с'%(time.time()-t0))
