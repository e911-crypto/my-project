import os,sys,numpy as np
import bpy
import hd785_frame_v3 as F, hd785_hyd_accum as A
for right in (False,True):
    fn=F.tower_fn(right); print("Т борт","R.H." if right else "L.H.")
    for y in (1.6,1.9,2.0,2.1,2.145,2.18,2.25,2.33,2.45):
        r=[]
        for z in (2.10,2.30,2.35,2.376,2.473,2.55,2.665,2.80,2.90):
            X=np.arange(1.12,0.70,-0.001); d=fn(np.c_[X,np.full_like(X,y),np.full_like(X,z)]); i=np.where(d<0)[0]; r.append("%.3f"%X[i[0]] if len(i) else "  —  ")
        print("Т y %.3f"%y,*r)
bpy.ops.wm.open_mainfile(filepath=os.environ["R"]+"/tx/ac/ac1.blend"); bpy.context.view_layer.update()
for cn,right in (("hyd_accum_L",False),("hyd_accum_R",True)):
    fn=F.tower_fn(right); r=[]
    for o in bpy.data.collections[cn].objects:
        me=o.data; me.calc_loop_triangles(); v=np.array([(o.matrix_world@q.co)[:] for q in me.vertices]); t=np.array([q.vertices[:] for q in me.loop_triangles]); T=v[t]
        # точки по треугольникам через ~6 мм — плоские листы одними вершинами не проверяются
        a=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)/2; k=np.minimum(np.ceil(a/2e-5).astype(int),4000); rng=np.random.default_rng(0); i=np.repeat(np.arange(len(T)),k); u=rng.random((len(i),2)); s=u.sum(1)>1; u[s]=1-u[s]
        p=T[i,0]+u[:,:1]*(T[i,1]-T[i,0])+u[:,1:]*(T[i,2]-T[i,0]); p=np.r_[v,p]; P=np.c_[np.abs(p[:,0]),p[:,2],-p[:,1]]; P=P[(P[:,2]>1.85)&(P[:,2]<3.1)]
        if len(P)==0: continue
        d=np.asarray(fn(P)); j=d.argmin()
        if d[j]<0.003: r.append((d[j]*1000,o.name,int((d<-0.0005).sum()),len(P),P[j].round(3)))
    r.sort(key=lambda q:q[0]); print("Т",cn,"ближе 3 мм к телу башни:",len(r))
    for q in r[:12]: print("Т   %6.2f мм %-38s внутри %d из %d  %s"%q)
