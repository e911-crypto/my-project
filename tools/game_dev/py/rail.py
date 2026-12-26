"""rail.py z0 z1 шаг glb… — верх и наружный край борта (x>0) по сечениям z, без кабины"""
import json,struct,sys,numpy as np
z0,z1,st=map(float,sys.argv[1:4])
for f in sys.argv[4:]:
    b=open(f,"rb").read(); n=struct.unpack("<I",b[12:16])[0]; j=json.loads(b[20:20+n]); B=b[28+n:]; T=[]
    def acc(i):
        a=j["accessors"][i]; v=j["bufferViews"][a["bufferView"]]; o=v.get("byteOffset",0)+a.get("byteOffset",0); c={"SCALAR":1,"VEC3":3}[a["type"]]; t={5126:"f4",5125:"u4",5123:"u2"}[a["componentType"]]; return np.frombuffer(B,t,a["count"]*c,o).reshape(-1,c)
    for nd in j["nodes"]:
        if "mesh" in nd:
            for p in j["meshes"][nd["mesh"]]["primitives"]: P=acc(p["attributes"]["POSITION"]).astype(float); T.append((nd["name"]+"/"+j["materials"][p["material"]]["name"],P[acc(p["indices"]).reshape(-1,3)]))
    print("==",f)
    for z in np.arange(z0,z1,st):
        R=[]
        for x in (.62,.66,.70,.74,.78,.82):      # луч вниз с y 2,3
            best=(-9,"")
            for nm,t in T:
                A,E1,E2=t[:,0],t[:,1]-t[:,0],t[:,2]-t[:,0]; D=E1[:,0]*E2[:,2]-E1[:,2]*E2[:,0]; D=np.where(abs(D)<1e-12,1e-12,D); px,pz=x-A[:,0],z-A[:,2]; u=(px*E2[:,2]-pz*E2[:,0])/D; v=(E1[:,0]*pz-E1[:,2]*px)/D; k=(u>=0)&(v>=0)&(u+v<=1)
                if k.any(): y=(A[:,1]+u*E1[:,1]+v*E2[:,1])[k].max(); best=max(best,(y,nm))
            R.append("%.3f %s"%(best[0],best[1][:14]))
        print("  z %.2f: "%z," | ".join(R))
