# обход граней против нормалей: деталь с обратным обходом игра не рисует (видно, что за ней). wind_chk.py <glb…>
import json, struct, sys, numpy as np
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}; NC={"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}
for fn in sys.argv[1:]:
    b=open(fn,"rb").read(); n=struct.unpack("<I",b[12:16])[0]; J=json.loads(b[20:20+n]); B=b[20+n+8:]
    def acc(i):
        a=J["accessors"][i]; v=J["bufferViews"][a["bufferView"]]; d=np.dtype(CT[a["componentType"]]); c=NC[a["type"]]; o=v.get("byteOffset",0)+a.get("byteOffset",0); st=v.get("byteStride",0)
        if st and st!=d.itemsize*c: return np.lib.stride_tricks.as_strided(np.frombuffer(B,d,offset=o,count=(st*(a["count"]-1)+d.itemsize*c)//d.itemsize),(a["count"],c),(st,d.itemsize)).astype(float)
        r=np.frombuffer(B,d,a["count"]*c,o).reshape(-1,c); r=r.astype(float if d.kind=="f" or a.get("normalized") else np.int64); return r/np.abs(np.iinfo(d).max) if a.get("normalized") else r
    R=[]
    for nd in J["nodes"]:
        if "mesh" not in nd: continue
        for p in J["meshes"][nd["mesh"]]["primitives"]:
            P=acc(p["attributes"]["POSITION"]); N=acc(p["attributes"]["NORMAL"]); I=acc(p["indices"]).reshape(-1,3).astype(int)
            g=np.cross(P[I[:,1]]-P[I[:,0]],P[I[:,2]]-P[I[:,0]]); a=np.linalg.norm(g,axis=1)/2; s=np.einsum("ij,ij->i",g,N[I].mean(1)); bad=(s<-1e-12)&(np.abs(s)>.5*2*a)
            if a[bad].sum()>1e-4: R.append((a[bad].sum(),a.sum(),nd["name"],J["materials"][p["material"]]["name"]))
    print(fn.split("models/")[-1]); [print("   %-12s %-10s обратных %.4f из %.4f м²"%(r[2],r[3],r[0],r[1])) for r in sorted(R,reverse=True)[:14]]
