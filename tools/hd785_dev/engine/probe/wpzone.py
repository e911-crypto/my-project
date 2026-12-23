import bpy, os, glob, numpy as np
import hd785_waterpump as W
R=os.environ["R"]; yc,zc=W.YC*1e3,abs(W.ZC)*1e3; xg=W.HG.X_GK*1e3
box={"прилив32":((8,-120,248),(92,35,328)),"соед23":((-5,100,205),(105,222,325)),"планка27":((-60,165,290),(10,215,330)),"фланец36":((225,-80,-75),(370,-55,75)),"колено":((112,-62,-95),(330,185,62)),
 "ушко18":((60,-118,-85),(102,-60,-45)),"полка27":((1255,-100,280),(1290,-20,500)),"полка27верх":((1290,-110,430),(1425,-20,545)),"труба5":((225,0,-215),(600,110,-95))}
P={}
fs=[f for f in glob.glob(R+"/n8/u/*.blend") if os.path.basename(f)[:-6] not in ("waterpump","pumpdrive_s","pumpdrive_repo","pumpdrive_v1","rail_px")]
for p in sorted(fs):
    f=os.path.basename(p)[:-6]; n0=set(bpy.data.objects)
    with bpy.data.libraries.load(p) as (s,d): d.objects=list(s.objects)
    bpy.context.view_layer.update()
    for o in d.objects:
        if o is None or o.type!="MESH" or not len(o.data.vertices): continue
        n=len(o.data.vertices); v=np.empty(n*3); o.data.vertices.foreach_get("co",v); v=v.reshape(-1,3); M=np.array(o.matrix_basis); v=(v@M[:3,:3].T+M[:3,3])*1e3
        q=np.stack([v[:,0]-xg,v[:,1]-zc,v[:,2]-yc],1)
        if f in ("alternator","starters","ecu"): continue
        near=np.all((q>[-70,-130,-240])&(q<[640,240,340]),1)
        if near.any(): P[f+"/"+o.name]=q[near].astype(np.float32)
        for k,(lo,hi) in box.items():
            m=np.all((q>lo)&(q<hi),1)
            if m.any(): t=q[m]; print(k,"|",f,o.name[:44],int(m.sum()),np.round(t.min(0)).astype(int),np.round(t.max(0)).astype(int))
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
np.savez(R+"/n8/new/wpzone.npz",**{k.replace("/","__"):v for k,v in P.items()}); print("деталей",len(P))
