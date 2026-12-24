import json,os,sys,numpy as np
d=json.load(open("tools/blender/data/hyd_hoses.json")); MB={3:127,5:200}
for k,v in d.items():
    if not k.startswith("acc_") and "acc_R" not in k: continue
    p=v.get("pts") if isinstance(v,dict) else v
    print(k,type(v).__name__,list(v.keys())[:12] if isinstance(v,dict) else len(v)); 
    if p is None: continue
    p=np.array(p,float)*(1000 if np.abs(np.array(p)).max()<20 else 1); a=p[1:-1]-p[:-2]; b=p[2:]-p[1:-1]; c=p[2:]-p[:-2]
    ar=np.linalg.norm(np.cross(a,b),axis=1)/2; R=np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1)*np.linalg.norm(c,axis=1)/(4*ar+1e-9); i=R[3:-3].argmin()+3
    print("   длина оси %.0f мм, мин. R %.0f мм в точке %d из %d"%(np.linalg.norm(np.diff(p,axis=0),axis=1).sum(),R[3:-3].min(),i,len(p)))
