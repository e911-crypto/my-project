"""cut.py вход выход : только детали, чьи рамки задевают изменённые места; рама обрезана до этих мест (оболочки целиком вне зон удалены, у отливок — грани вне зон)."""
import bpy,sys,time,numpy as np,bmesh
from mathutils import Vector
t0=time.time(); bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.preferences.filepaths.save_version=0
rt=lambda z:2.309-.1827*z
Z=[(.50,rt(z)-.21 if z>-1.6 else rt(z)-.17,z,.63,rt(z)+.02,z+.2) for z in np.arange(-2.5,1.7,.2)]      # лотки 18 и 21 вдоль лонжерона
Z+=[(.53,1.84,1.60,.80,2.07,2.12),(.54,1.84,-.30,.61,2.32,-.06),(.58,2.05,2.22,.80,2.66,2.52),(.95,2.20,2.15,1.52,3.02,3.02)]    # нос лотка и проушина; стойка 15; кронштейн 7; коробка жгутов
Z=np.array(Z); w=bpy.context.scene.collection; keep=0; dead=[]
for o in bpy.data.objects:
    if o.type!='MESH' or not o.users_collection: continue
    m=np.array(o.matrix_world); C=np.array([c[:] for c in o.bound_box])@m[:3,:3].T+m[:3,3]; P=np.c_[C[:,0],C[:,2],-C[:,1]]; a,b=P.min(0),P.max(0)
    if ((a<=Z[:,3:]).all(1)&(b>=Z[:,:3]).all(1)).any(): keep+=1
    else: dead.append(o)
bpy.data.batch_remove(dead); bpy.data.batch_remove([m for m in bpy.data.meshes if m.users==0])
print('осталось',keep,'%.0f с'%(time.time()-t0)); bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2],compress=False); print('SAVED %.0f с'%(time.time()-t0))
