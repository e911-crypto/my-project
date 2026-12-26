import json,struct,numpy as np
for f,z0,z1,y0,y1 in (("hiluxn",.59,.72,1.56,1.68),("patriotn",.31,.41,1.70,1.86),("l200n",.43,.56,1.57,1.70)):
    b=open("game/assets/models/%s/salon.glb"%f,"rb").read(); n=struct.unpack("<I",b[12:16])[0]; j=json.loads(b[20:20+n]); B=b[28+n:]; T=[]
    def acc(i):
        a=j["accessors"][i]; v=j["bufferViews"][a["bufferView"]]; o=v.get("byteOffset",0)+a.get("byteOffset",0); c={"SCALAR":1,"VEC3":3}[a["type"]]; t={5126:"f4",5125:"u4",5123:"u2"}[a["componentType"]]; return np.frombuffer(B,t,a["count"]*c,o).reshape(-1,c)
    for nd in j["nodes"]:
        if "mesh" not in nd: continue
        for p in j["meshes"][nd["mesh"]]["primitives"]:
            t=(acc(p["attributes"]["POSITION"])+np.array(nd.get("translation",[0,0,0])))[acc(p["indices"]).reshape(-1,3)]; k=(abs(t[:,:,0]).min(1)<.06)&(t[:,:,1].max(1)>y0-.1)&(t[:,:,1].min(1)<y1)&(t[:,:,2].max(1)>z0)&(t[:,:,2].min(1)<z1); T.append((nd["name"]+"/"+j["materials"][p["material"]]["name"],t[k]))
    print("==",f)
    for z in np.arange(z0,z1,.01):      # сечение плоскостью z
        R=[]
        for nm,t in T:
            s=t[:,:,2]-z; P=[]
            for a,c in ((0,1),(1,2),(2,0)):
                k=s[:,a]*s[:,c]<0; q=s[k,a]/(s[k,a]-s[k,c]); P.append(t[k,a]+(t[k,c]-t[k,a])*q[:,None])
            P=np.concatenate(P) if P else np.zeros((0,3)); P=P[(abs(P[:,0])<.05)&(P[:,1]>y0-.1)&(P[:,1]<y1)]
            if len(P): R.append("%s x±%.3f y %.3f…%.3f"%(nm,abs(P[:,0]).max(),P[:,1].min(),P[:,1].max()))
        print("  z %.2f: "%z," | ".join(R))
