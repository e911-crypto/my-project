import bpy,os,sys,time
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
import hd785_reservoir as M, mlib
t=time.time(); c=bpy.data.collections.new("cooling"); bpy.context.scene.collection.children.link(c); r=M.build_reservoir(c,mlib.std_mats()); print("ИТОГ бачок",len(r),"деталей",round(time.time()-t),"с")
import hd785_frame_dims as D
from mathutils import Vector as V
def mc(o):
    P=[o.matrix_basis@v.co for v in o.data.vertices]; return V((sum(p.x for p in P)/len(P),sum(p.z for p in P)/len(P),-sum(p.y for p in P)/len(P)))
B=[("голова",x,y) for x,y in D.HEAD_CLIPS]+[("задняя",x,y) for x,y in D.POST_R_BACK_BOSSES]
for tag,x,y in B:
    q=[(((mc(o)-V((x,y,0))).xy).length*1e3,o.name) for o in r if o.name.startswith("bolt@01010-810")]; q.sort(); print("ИТОГ",tag,(x,y),"ближайший болт: сдвиг %.1f мм"%q[0][0],q[0][1])
for n in ("hose_overflow","tube_drain"):
    o=[o for o in r if o.name.startswith(n)][0]; z=[v.co.z for v in o.data.vertices]; print("ИТОГ",n,"низ y %.3f"%min(z))
bpy.ops.wm.save_as_mainfile(filepath=os.environ["R"]+"/tx/fx/rs.blend",compress=True)
