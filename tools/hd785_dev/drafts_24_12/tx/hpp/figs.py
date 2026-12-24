import bpy,os,sys,numpy as np
sys.path.insert(0,os.environ['R']+'/tx/hpp'); import fig
bpy.ops.wm.open_mainfile(filepath=os.environ['R']+'/tx/hpp/pipes.blend')
def mesh(pat):
    A=[];B=[];n=0
    for o in bpy.data.objects:
        if o.type=='MESH' and any(p in o.name for p in pat):
            me=o.data; me.calc_loop_triangles(); v=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); m=np.array(o.matrix_world); v=v@m[:3,:3].T+m[:3,3]
            t=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',t); A.append(v); B.append(t.reshape(-1,3)+n); n+=len(v)
    V=np.concatenate(A)*1000; return np.stack([V[:,0],V[:,2],-V[:,1]],1),np.concatenate(B)
J={'83241':(['561-61-83241'],370,(130,95,570,705),2),'8A340':(['561-61-8A340'],370,(730,150,930,360),4),'84162':(['561-61-84162'],371,(400,330,560,570),4),'8A631':(['561-61-8A631'],371,(545,310,820,490),4),'8A610':(['561-61-8A610'],371,(815,145,1015,345),4),'83720':(['561-61-83720'],371,(560,265,650,315),10),'83241e':(['561-61-83241'],370,(135,580,250,705),8),'8A610b':(['561-61-8A610'],371,(815,145,1015,345),7),'cpl':(['07332-12000','07332-62000'],371,(790,370,905,470),8)}
C0={'83241e':(-222,-571)}; RG={'83241e':6}
for k in sys.argv[1:]:
    p,f,b,sc=J[k]; V,F=mesh(p); fig.go(V,F,f,b,'o_'+k,sc=sc,c0=C0.get(k),rng=RG.get(k,60))
