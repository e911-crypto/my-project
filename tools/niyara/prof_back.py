import bpy, sys, numpy as np
sys.path.insert(0,"work"); import reomlib as RL
a=sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); o=bpy.data.objects["cm_reom"]
co0=np.array([v.co[:] for v in o.data.vertices]); J=RL.joints(co0); zh=J["thigh.L_head"][2]
dg=bpy.context.evaluated_depsgraph_get(); em=o.evaluated_get(dg).to_mesh(); V=np.array([v.co[:] for v in em.vertices])
m=(V[:,0]>0.0)&(V[:,0]<0.2)
for dz in np.arange(0.06,-0.42,-0.02):
    s=m&(np.abs(V[:,2]-zh-dz)<0.005)
    print("%+.2f back %.1f front %.1f"%(dz, V[s,1].max()*1e3, V[s,1].min()*1e3))
