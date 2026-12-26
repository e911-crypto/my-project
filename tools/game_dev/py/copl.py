"""copl.py x0 x1 y0 y1 z0 z1 glb… — совпадающие поверхности: лучи по трём осям в коробке, пары попаданий ближе 1,5 мм из разных деталей или материалов"""
import json,struct,sys,numpy as np, collections
q=list(map(float,sys.argv[1:7])); T=[]; NM=[]
for f in sys.argv[7:]:
    b=open(f,"rb").read(); n=struct.unpack("<I",b[12:16])[0]; j=json.loads(b[20:20+n]); B=b[28+n:]
    def acc(i):
        a=j["accessors"][i]; v=j["bufferViews"][a["bufferView"]]; o=v.get("byteOffset",0)+a.get("byteOffset",0); c={"SCALAR":1,"VEC3":3}[a["type"]]; t={5126:"f4",5125:"u4",5123:"u2"}[a["componentType"]]; return np.frombuffer(B,t,a["count"]*c,o).reshape(-1,c)
    for nd in j["nodes"]:
        if "mesh" not in nd: continue
        for p in j["meshes"][nd["mesh"]]["primitives"]:
            t=(acc(p["attributes"]["POSITION"])+np.array(nd.get("translation",[0,0,0])))[acc(p["indices"]).reshape(-1,3)].astype(float); k=np.ones(len(t),bool)
            for i in range(3): k&=(t[:,:,i].max(1)>q[2*i])&(t[:,:,i].min(1)<q[2*i+1])
            if k.any(): T.append(t[k]); NM+=[nd["name"]+"/"+j["materials"][p["material"]]["name"]]*int(k.sum())
T=np.concatenate(T); NM=np.array(NM); C=collections.Counter(); EX={}; rng=np.random.default_rng(1)
for ax in range(3):
    u,v=[i for i in range(3) if i!=ax]; A,E1,E2=T[:,0],T[:,1]-T[:,0],T[:,2]-T[:,0]; D=E1[:,u]*E2[:,v]-E1[:,v]*E2[:,u]; ok=abs(D)>1e-10
    for _ in range(1500):
        pu,pv=rng.uniform(q[2*u],q[2*u+1]),rng.uniform(q[2*v],q[2*v+1]); x,y=pu-A[:,u],pv-A[:,v]; d=np.where(ok,D,1); a=(x*E2[:,v]-y*E2[:,u])/d; b_=(E1[:,u]*y-E1[:,v]*x)/d; k=np.where(ok&(a>=0)&(b_>=0)&(a+b_<=1))[0]
        if len(k)<2: continue
        w=A[k,ax]+a[k]*E1[k,ax]+b_[k]*E2[k,ax]; o=np.argsort(w); k,w=k[o],w[o]
        for i in range(len(k)-1):
            if w[i+1]-w[i]<.0015 and q[2*ax]<w[i]<q[2*ax+1]: key=tuple(sorted((NM[k[i]],NM[k[i+1]]))); C[key]+=1; p=np.zeros(3); p[ax],p[u],p[v]=w[i],pu,pv; EX.setdefault(key,(p.round(3),round((w[i+1]-w[i])*1000,2)))
for k,c in C.most_common(14): print(c,k,*EX[k])
