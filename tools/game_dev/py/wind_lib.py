import json, struct, numpy as np
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}; NC={"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}
def load(fn):      # (узел, материал, точки, нормали, грани)
    b=open(fn,"rb").read(); n=struct.unpack("<I",b[12:16])[0]; J=json.loads(b[20:20+n]); B=b[20+n+8:]
    def acc(i):
        a=J["accessors"][i]; v=J["bufferViews"][a["bufferView"]]; d=np.dtype(CT[a["componentType"]]); c=NC[a["type"]]; o=v.get("byteOffset",0)+a.get("byteOffset",0); st=v.get("byteStride",0)
        if st and st!=d.itemsize*c: r=np.lib.stride_tricks.as_strided(np.frombuffer(B,d,offset=o,count=(st*(a["count"]-1)+d.itemsize*c)//d.itemsize),(a["count"],c),(st,d.itemsize))
        else: r=np.frombuffer(B,d,a["count"]*c,o).reshape(-1,c)
        return r
    for nd in J["nodes"]:
        if "mesh" in nd:
            t=np.array(nd.get("translation",[0,0,0]),float)
            for p in J["meshes"][nd["mesh"]]["primitives"]: yield nd["name"],J["materials"][p["material"]]["name"],acc(p["attributes"]["POSITION"]).astype(float)+t,acc(p["attributes"]["NORMAL"]).astype(float),acc(p["indices"]).reshape(-1,3).astype(int)
