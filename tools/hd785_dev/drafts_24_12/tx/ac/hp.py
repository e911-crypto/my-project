import json,numpy as np
d=json.load(open("tools/blender/data/hyd_hoses.json"))
for k in ("acc_R2","acc_R3","acc_R8"):
    v=d[k]; p=np.array(v["pts"],float)*1000; print(k,"rep",json.dumps(v["rep"],ensure_ascii=False)[:400])
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    a=p[1:-1]-p[:-2]; b=p[2:]-p[1:-1]; c=p[2:]-p[:-2]; ar=np.linalg.norm(np.cross(a,b),axis=1)/2; Rr=np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1)*np.linalg.norm(c,axis=1)/(4*ar+1e-9)
    print("   s:R ",*["%d:%d"%(s[i+1],min(Rr[i],999)) for i in range(0,len(Rr),2)])
    print("   точки (x,y,z местн.)",*["(%d,%d,%d)"%tuple(p[i]) for i in range(0,len(p),6)])
