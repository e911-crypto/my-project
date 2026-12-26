import json,struct,sys,numpy as np
for f,y0,y1 in (("hiluxn",1.50,1.72),("patriotn",1.64,1.86),("l200n",1.52,1.74)):
    b=open("game/assets/models/%s/salon.glb"%f,"rb").read(); n=struct.unpack("<I",b[12:16])[0]; j=json.loads(b[20:20+n]); B=b[28+n:]
    def acc(i):
        a=j["accessors"][i]; v=j["bufferViews"][a["bufferView"]]; o=v.get("byteOffset",0)+a.get("byteOffset",0); return np.frombuffer(B,"f4",a["count"]*3,o).reshape(-1,3)
    print("==",f)
    for nd in j["nodes"]:
        if "mesh" not in nd: continue
        T=np.array(nd.get("translation",[0,0,0]))
        for p in j["meshes"][nd["mesh"]]["primitives"]:
            V=acc(p["attributes"]["POSITION"])+T
            for a in np.arange(y0,y1,.02):
                k=(abs(V[:,0])<.02)&(V[:,1]>=a)&(V[:,1]<a+.02)&(V[:,2]>.2)&(V[:,2]<.9)
                if k.any(): print("  y %.2f"%a,nd["name"],j["materials"][p["material"]]["name"],"z %.3f…%.3f"%(V[k,2].min(),V[k,2].max()),k.sum())
