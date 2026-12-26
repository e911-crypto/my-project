import bpy,sys,numpy as np
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); b=[float(x) for x in sys.argv[2].split(",")]
for o in bpy.context.scene.objects:
    if o.type!="MESH": continue
    P=np.array([v.co for v in o.data.vertices]); G=np.c_[P[:,0],P[:,2],-P[:,1]]; k=((G>[b[0],b[2],b[4]])&(G<[b[1],b[3],b[5]])).all(1)
    if k.any(): print(o.name,int(k.sum()),"из",len(P),G.min(0).round(2),G.max(0).round(2),o.data.materials[0].name)
