import bpy,os,sys,re,numpy as np,hd785_tx_case as C,hd785_tx_out as O
R=os.environ["R"]; h=O.mill_case(); print("вырезов",len(h)); O.rear_holes()
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update()
def geo(o):
    me=o.data; n=len(me.vertices); v=np.empty(n*3,np.float32); me.vertices.foreach_get("co",v); m=np.array(o.matrix_world); P=v.reshape(-1,3)@m[:3,:3].T+m[:3,3]; return np.stack([P[:,0],P[:,2],-P[:,1]],1)*1e3
def cutd(P,h):                                                  # точка внутри вырезов?
    k=np.zeros(len(P),bool)
    for c in h:
        if len(c)==2: a,b=np.array(c[0],float),np.array(c[1],float); k|=((P>=np.minimum(a,b)-.3)&(P<=np.maximum(a,b)+.05)).all(1)
        else:
            p=np.array(c[0],float); a=np.array(c[1],float); a/=np.linalg.norm(a); d=(P-p)@a; q=np.linalg.norm(P-p-d[:,None]*a,axis=1); k|=(d>=-.05)&(d<=c[3]+.05)&(q<=c[2]+1.1)
    return k
H=[(C.case_field,h),(C.rear_field,O.rear_holes())]
for o in bpy.data.objects:
    if o.type!="MESH": continue
    P=geo(o)
    for nm,(f,hh) in zip(("корпус","задний"),H):
        q=P[(P[:,0]>10)&(P[:,0]<840)] if nm=="корпус" else P[P[:,0]>826]
        if not len(q): continue
        d=f(q); k=d<-.8
        if not k.any(): continue
        q,d=q[k],d[k]; k=~cutd(q,hh)
        if k.sum()>2: print("ВНУТРИ %s %-52s n %d до %.1f"%(nm,o.name[:52],k.sum(),-d[k].min()),q[k].min(0).round(0),q[k].max(0).round(0))
