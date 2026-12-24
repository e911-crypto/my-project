import bpy,os,bmesh,numpy as np
from mathutils import Vector as V
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
import hd785_hyd_lib as HL, mlib
M=mlib.std_mats()
try: HL.mats(M)
except Exception as e: print("mats",e)
c=bpy.data.collections.new("clip"); bpy.context.scene.collection.children.link(c)
for i,s in enumerate((1,-1)):
    o,p,n=HL.pclip(c,M,"X","04434-51410",V((0.06*i,0,0)),V((0,1,0)),V((1,0,0)),0.0085,0.020,0.002,0.030,0.0055,side=s)
    b=bmesh.new(); b.from_mesh(o.data); a=np.array([v.co[:] for v in b.verts])
    print("ИТОГ side",s,"рёбра",sum(not e.is_manifold for e in b.edges),"объём см3 %.2f"%(b.calc_volume()*1e6),"габарит мм",np.round(a.min(0)*1000,1),np.round(a.max(0)*1000,1),"болт",np.round(np.array(p[:])*1000,2),"n",[round(q,2) for q in n],"род",1-(len(b.verts)-len(b.edges)+len(b.faces))/2)
bpy.ops.wm.save_as_mainfile(filepath=os.environ["R"]+"/tx/fx/cp.blend")
