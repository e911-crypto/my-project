"""python3 mirpos.py glb… : детали у салонного зеркала (|x|<.2, верх кабины) — материал и рамка"""
import json,struct,sys,numpy as np
for f in sys.argv[1:]:
    b=open(f,"rb").read(); n=struct.unpack("<I",b[12:16])[0]; j=json.loads(b[20:20+n]); B=b[28+n:]
    def acc(i):
        a=j["accessors"][i]; v=j["bufferViews"][a["bufferView"]]; o=v.get("byteOffset",0)+a.get("byteOffset",0); c={"SCALAR":1,"VEC3":3,"VEC2":2}[a["type"]]; t={5126:"f4",5125:"u4",5123:"u2"}[a["componentType"]]; return np.frombuffer(B,t,a["count"]*c,o).reshape(-1,c)
    print("==",f)
    for nd in j["nodes"]:
        if "mesh" in nd:
            for p in j["meshes"][nd["mesh"]]["primitives"]:
                P=acc(p["attributes"]["POSITION"])+np.array(nd.get("translation",[0,0,0])); m=j["materials"][p["material"]]["name"]
                if "mirr" in m or "glass" in m: print("  ",nd["name"],m,P.min(0).round(3),P.max(0).round(3))
