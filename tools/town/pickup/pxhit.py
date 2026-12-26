"""python3 pxhit.py "ex,ey,ez,tx,ty,tz,fov" ширина высота px,py … -- glb… : какая деталь под точкой кадра vw.py"""
import json,struct,sys,numpy as np
v=[float(q) for q in sys.argv[1].split(",")]; W,H=int(sys.argv[2]),int(sys.argv[3]); a=sys.argv[4:]; i=a.index("--"); px,fs=a[:i],a[i+1:]
e,t=np.array(v[:3]),np.array(v[3:6]); f=t-e; f/=np.linalg.norm(f); r=np.cross(f,[0,1,0]); r/=np.linalg.norm(r); u=np.cross(r,f); k=np.tan(np.radians(v[6])/2)/(max(W,H)/2)
S=[]
for q in fs:
    b=open(q,"rb").read(); n=struct.unpack("<I",b[12:16])[0]; j=json.loads(b[20:20+n]); B=b[28+n:]
    def acc(i):
        a=j["accessors"][i]; v=j["bufferViews"][a["bufferView"]]; o=v.get("byteOffset",0)+a.get("byteOffset",0); c={"SCALAR":1,"VEC3":3,"VEC2":2}[a["type"]]; t={5126:"f4",5125:"u4",5123:"u2"}[a["componentType"]]; return np.frombuffer(B,t,a["count"]*c,o).reshape(-1,c)
    for nd in j["nodes"]:
        if "mesh" in nd:
            for p in j["meshes"][nd["mesh"]]["primitives"]: S.append((nd["name"],j["materials"][p["material"]]["name"],acc(p["attributes"]["POSITION"])[acc(p["indices"]).reshape(-1,3)].astype(float)))
for q in px:
    x,y=[float(c) for c in q.split(",")]; d=f+r*(x-W/2)*k-u*(y-H/2)*k; d/=np.linalg.norm(d); R=[]
    for nm,m,T in S:
        A=T[:,0]-e; E1,E2=T[:,1]-T[:,0],T[:,2]-T[:,0]; P=np.cross(d,E2); D=(E1*P).sum(1); D=np.where(abs(D)<1e-14,1e-14,D); s=-(A*P).sum(1)/D; Q=np.cross(-A,E1); w=(Q@d)/D; z=(E2*Q).sum(1)/D
        for g in np.where((s>=0)&(w>=0)&(s+w<=1)&(z>.05))[0]: R.append((z[g],nm,m,np.round(e+d*z[g],3).tolist(),"лицо" if D[g]>0 else "изнанка"))
    print(q,sorted(R)[:4])
