import bpy,sys,os,numpy as np
import hd785_frame_v3 as FV
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update(); n=0
for cn,right in (("hyd_accum_L",False),("hyd_accum_R",True)):
    fn=FV.tower_fn(right) if FV.tower_fn.__code__.co_argcount==1 else (lambda P,r=right:FV.tower_fn(P,r)); r=[]
    for o in bpy.data.collections[cn].objects:
        v=np.array([o.matrix_world@q.co for q in o.data.vertices]); P=np.c_[np.abs(v[:,0]),v[:,2],-v[:,1]]; P=P[(P[:,2]>1.7)&(P[:,2]<3.1)]
        if len(P)==0: continue
        d=np.asarray(fn(P)); i=d.argmin(); n+=len(P)
        if d[i]<0.004: r.append((d[i]*1000,o.name,int((d<0).sum()),P[i].round(3)))
    r.sort(key=lambda q:q[0]); print(cn,"деталей ближе 4 мм:",len(r))
    for q in r[:26]: print("   %6.2f мм  %-40s внутри %d  |x|,y,z %s"%(q[0],q[1],q[2],q[3]))
print("точек",n)
