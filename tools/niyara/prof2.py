import bpy, sys, numpy as np
a=sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); o=bpy.data.objects["cm_reom"]
for m in o.modifiers:
    if m.type=='NODES': m.show_viewport=False
dg=bpy.context.evaluated_depsgraph_get(); em=o.evaluated_get(dg).to_mesh(); V=np.array([v.co[:] for v in em.vertices])
c=(np.abs(V[:,0])<0.01)&(V[:,2]>0.6)&(V[:,2]<0.95); zc=V[c&(np.abs(V[:,1]-0.03)<0.08)][:,2].min()
print("zc %.3f"%zc)
for dz in np.arange(0.30,-0.10,-0.02):
    s=(np.abs(V[:,2]-zc-dz)<0.004)&(V[:,1]>0.0)
    b=s&(np.abs(np.abs(V[:,0])-0.08)<0.02); cc=s&(np.abs(V[:,0])<0.006); w=np.abs(V[:,2]-zc-dz)<0.004
    print("%+.2f  back(x~8cm) %5.0f  center %5.0f  halfwidth %4.0f"%(dz, V[b,1].max()*1e3 if b.any() else -1, V[cc,1].max()*1e3 if cc.any() else -1, np.abs(V[w&(V[:,1]>-0.05)&(np.abs(V[:,0])<0.25),0]).max()*1e3))
