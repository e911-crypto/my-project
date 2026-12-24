# проба линии ствола Ø23: длина, радиус, зазоры до соседей (hz.npz); печатает и прежнюю линию
import bpy, bmesh, os, re, numpy as np
from mathutils.bvhtree import BVHTree
import hd785_tx_ctrl as T, hd785_eng_lib as L
from hd785_tx_ctrl import *
R_=os.environ["R"]; Z=np.load(R_+"/tx/mnt/hz.npz"); N=Z["N"]; bad=np.array(["wiring_harness" in n for n in N]); k=~bad[Z["I"]]; TT=Z["T"][k]; II=Z["I"][k]
bv=BVHTree.FromPolygons([tuple(p) for p in TT.reshape(-1,3).tolist()],[(3*i,3*i+1,3*i+2) for i in range(len(TT))])
src=open(T.__file__).read(); i=src.index("    T1 = wire(bm, ["); old=src[i:src.index("\n",i)]
# скобы ствола — из последнего запуска build_sensors
import mlib; c=bpy.data.collections.new("p"); bpy.context.scene.collection.children.link(c); T.build_sensors(c,mlib.std_mats()); C=T.CLP
R,F,up=V(1,0,0),V(-1,0,0),V(0,1,0); pin=lambda key,d:(C[key],d); t2=nrm(np.cross(nrm(V(0,-0.94,-0.342)),X_)); t2=t2 if t2[2]>0 else -t2; J=V(835,139,521)
def run(txt,nm):
    bm=bmesh.new(); env=dict(globals()); env["bm"]=bm; exec(txt.strip(),env); Y=np.array(env["T1"],float); d=np.linalg.norm(np.diff(Y,axis=0),axis=1); s=np.concatenate([[0],np.cumsum(d)]); j=np.argmin(np.linalg.norm(Y-np.array(C["2"]),axis=1)); r,at=L.bend([V(p) for p in Y[:j+20]])
    print(nm,"длина до скобы 2: %.0f мм, наименьший радиус %.0f в (%.0f,%.0f,%.0f)"%(s[j],r,*at)); m={}
    for q,p in enumerate(Y[:j-8]):
        for co,no,ix,ds in bv.find_nearest_range(tuple(p),11.3+14) if False else [bv.find_nearest(tuple(p))]:
            n=N[II[ix]].split("|")[0]; g=ds-11.3
            if n not in m or g<m[n][0]: m[n]=(g,p.round(0),s[q])
    for n,(g,p,q) in sorted(m.items(),key=lambda t:t[1][0])[:7]: print("   зазор %.1f мм у %s  %s"%(g,n[:46],p))
    return Y
run(old,"прежняя")
a="(900, 106, 520), (965, 72, 514), (1015, 52, 494), (1032, 56, 462), (1010, 96, 420), (972, 158, 356), (935, 218, 275)"; assert a in old
for nm,b in (("В","(888, 112, 530), (935, 88, 534), (978, 92, 518), (999, 108, 482), (995, 140, 436), (974, 192, 374), (943, 246, 292)"),
             ("Г","(880, 104, 534), (925, 72, 538), (970, 80, 526), (997, 106, 490), (996, 146, 440), (977, 202, 378), (946, 254, 296)"),
             ("Д","(880, 100, 535), (925, 66, 540), (972, 78, 530), (998, 112, 494), (997, 160, 448), (978, 216, 386), (948, 262, 304)")):
    run(old.replace(a,b).replace("(911, 262, 200)","(917, 274, 206)"),nm)
