# Грубость сеток: число граней и доля длины рёбер с видимым изломом 8…35° (скруглённое место, собранное из плоских граней)
import sys, json, struct, numpy as np
def load(p):
    b=open(p,"rb").read(); n=struct.unpack("<I",b[12:16])[0]; j=json.loads(b[20:20+n]); o=20+n; bl=struct.unpack("<I",b[o:o+4])[0]; d=b[o+8:o+8+bl]
    def acc(i):
        a=j["accessors"][i]; v=j["bufferViews"][a["bufferView"]]; t={5126:"<f4",5125:"<u4",5123:"<u2",5121:"u1",5122:"<i2",5120:"i1"}[a["componentType"]]; c={"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}[a["type"]]
        off=v.get("byteOffset",0)+a.get("byteOffset",0); st=v.get("byteStride",0); sz=np.dtype(t).itemsize*c
        if st and st!=sz: return np.stack([np.frombuffer(d,t,c,off+k*st) for k in range(a["count"])])
        return np.frombuffer(d,t,a["count"]*c,off).reshape(-1,c)
    for nd in j["nodes"]:
        if "mesh" not in nd: continue
        for p_ in j["meshes"][nd["mesh"]]["primitives"]:
            if "POSITION" not in p_["attributes"] or "indices" not in p_: continue
            yield nd.get("name","?"), j["materials"][p_["material"]].get("name","?") if "material" in p_ else "-", acc(p_["attributes"]["POSITION"]).astype(float), acc(p_["indices"]).reshape(-1,3).astype(int)
if __name__ == '__main__':
  for f in sys.argv[1:]:
      tot=0; R=[]
      try:
          for nm,mt,V,F in load(f):
              tot+=len(F); s=np.abs(V).max(); u,w=np.unique(np.round(V/s*2e5).astype(np.int64),axis=0,return_inverse=True); w=w.ravel(); T=w[F]; P=np.zeros((len(u),3)); P[w]=V
              n=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]); a=np.linalg.norm(n,axis=1); k=a>1e-12; T=T[k]; n=n[k]/a[k][:,None]
              E=np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),axis=1); fi=np.tile(np.arange(len(T)),3); o=np.lexsort((E[:,1],E[:,0])); E=E[o]; fi=fi[o]; q=np.where((E[1:]==E[:-1]).all(1))[0]
              an=np.degrees(np.arccos(np.clip((n[fi[q]]*n[fi[q+1]]).sum(1),-1,1))); L=np.linalg.norm(P[E[q,0]]-P[E[q,1]],axis=1); g=(an>11)&(an<42)
              R.append(((L*g*an).sum(),L[g].sum(),nm,mt,len(F)))
      except Exception as e: print(f,"—",e); continue
      R.sort(reverse=True); print(f"{f.split('models/')[-1]:44s} граней {tot:8d}; видимых изломов {sum(r[1] for r in R):7.1f} м;", "; ".join(f"{r[2]}/{r[3]} {r[1]:.1f}м({r[4]})" for r in R[:7]))
