import bpy,sys,numpy as np
bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
for o in sorted(bpy.context.scene.objects,key=lambda o:o.name):
    if o.type!="MESH" or not len(o.data.vertices): continue
    P=np.array([v.co for v in o.data.vertices]); G=np.c_[P[:,0],P[:,2],-P[:,1]]; lo,hi=G.min(0),G.max(0)
    if max(abs(lo[0]),abs(hi[0]))>=1.10 or hi[1]>2.85 or lo[2]<-3.75: print(o.name[2:],len(P),lo.round(2),hi.round(2),o.data.materials[0].name)
