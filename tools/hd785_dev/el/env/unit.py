"""Точки поверхности узлов стенда → npy (для extra): unit.py выход.npy файл.blend …"""
import bpy,sys,numpy as np; rng=np.random.default_rng(2); PT=[]
for f in sys.argv[2:]:
    bpy.ops.wm.open_mainfile(filepath=f)
    for o in bpy.data.objects:
        if o.type!="MESH" or not len(o.data.vertices): continue
        me=o.data; n=len(me.vertices); v=np.empty(n*3,np.float32); me.vertices.foreach_get("co",v); M=np.array(o.matrix_world); v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]; v=np.stack([v[:,0],v[:,2],-v[:,1]],1)
        me.calc_loop_triangles(); T=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get("vertices",T); T=T.reshape(-1,3); A,B,C=v[T[:,0]],v[T[:,1]],v[T[:,2]]; ar=.5*np.linalg.norm(np.cross(B-A,C-A),axis=1); q=(ar/36e-6*1.5).astype(int); m=q>0; r=np.repeat(np.nonzero(m)[0],q[m]); s,w=rng.random(len(r)),rng.random(len(r)); f_=s+w>1; s[f_]=1-s[f_]; w[f_]=1-w[f_]
        P=np.concatenate([v,A[r]+(B-A)[r]*s[:,None]+(C-A)[r]*w[:,None]]); PT.append(np.unique(np.round(P/.006).astype(np.int32),axis=0)*.006)
np.save(sys.argv[1],np.concatenate(PT).astype(np.float32)); print("точек",sum(map(len,PT)))
