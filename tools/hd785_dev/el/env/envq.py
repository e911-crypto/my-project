"""Запросы к облаку точек сцены (шаг 8 мм): near — что рядом с трассой, ray — первая поверхность по лучу. Оси машины, метры."""
import numpy as np, json, re, sys, os
D=(__import__("os").environ.get("HD785_EL",__import__("os").environ["HD785_WORK"]+"/el")+"/env/"); H=0.008
N=json.load(open(D+"names.json")); NAMES=N["names"]; BB=np.array(N["bb"])
if not os.path.exists(D+"k.npy"):
    z=np.load(D+"env.npz"); p,i=z["p"].astype(np.int64),z["i"]; k=((p[:,0]+2048)<<24)|((p[:,1]+2048)<<12)|(p[:,2]+2048); o=np.argsort(k,kind="stable"); np.save(D+"k.npy",k[o]); np.save(D+"i.npy",i[o])
K=np.load(D+"k.npy",mmap_mode="r"); I=np.load(D+"i.npy",mmap_mode="r")
def off(R):
    n=int(np.ceil(R/H))+1; g=np.arange(-n,n+1); G=np.stack(np.meshgrid(g,g,g,indexing="ij"),-1).reshape(-1,3); return G[np.linalg.norm(G,axis=1)*H<=R+H]
def key(q): return ((q[...,0]+2048)<<24)|((q[...,1]+2048)<<12)|(q[...,2]+2048)
def near(P,R,skip=None,keep=None,top=12):
    """P (n,3) — точки оси, R — радиус поиска: ближайшие детали [(расстояние, имя, точка)]"""
    P=np.asarray(P,float); O=off(R); best={}; sk=re.compile(skip) if skip else None; kp=re.compile(keep) if keep else None
    for p in P:
        q=np.round(p/H).astype(np.int64)+O; k=key(q); a=np.searchsorted(K,k,"left"); b=np.searchsorted(K,k,"right"); m=b>a
        if not m.any(): continue
        d=np.linalg.norm(q[m]*H-p,axis=1)
        for u,v,w in zip(a[m],b[m],d):
            for j in I[u:v]:
                if j not in best or w<best[j][0]: best[j]=(w,p)
    r=sorted((round(float(v[0]),4),NAMES[j],[round(float(x),3) for x in v[1]]) for j,v in best.items() if not (sk and sk.search(NAMES[j])) and not (kp and not kp.search(NAMES[j]))); return r[:top]
def ray(p,d,L=1.0,skip=None,keep=None):
    p,d=np.asarray(p,float),np.asarray(d,float); d=d/np.linalg.norm(d); sk=re.compile(skip) if skip else None; kp=re.compile(keep) if keep else None; out=[]; seen=set()
    for t in np.arange(0,L,H/2):
        q=np.round((p+d*t)/H).astype(np.int64); k=key(q); a,b=np.searchsorted(K,k,"left"),np.searchsorted(K,k,"right")
        for j in I[a:b]:
            if j in seen or (sk and sk.search(NAMES[j])) or (kp and not kp.search(NAMES[j])): continue
            seen.add(j); out.append((round(float(t),3),NAMES[j]))
    return out
def find(rx): r=re.compile(rx); return [(n,BB[i].round(3).tolist()) for i,n in enumerate(NAMES) if r.search(n)]
