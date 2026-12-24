import bpy,os,json,sys,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=os.environ["R"]; import hd785_hyd_accum as A, hd785_hyd_lib as H
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update()
import math
h=json.load(open("tools/blender/data/hyd_hoses.json")); C=bpy.data.collections["hyd_accum_R"]
OWN={"acc_R2":"02767-00308","acc_R3":"02766-00311","acc_R8":"02766-00513"}; OD={"acc_R2":18,"acc_R3":18,"acc_R8":24}
T={}
for o in bpy.data.objects:
    if o.type!="MESH" or not len(o.data.polygons): continue
    if o.users_collection[0].name=="hyd_accum_L": continue
    m=o.matrix_world; T[o.name]=BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
# ось рукава берётся из самой сетки: центры колец армирования
for k,pn in OWN.items():
    ob=[o for o in C.objects if pn in o.name and o.name.startswith("hose@")][0]
    P=np.array(h[k]["pts"]); m=None
    # перенос «местные → машина»: по модулю
    sx=-1; e=A.ORG[sx]
    Q=[Vector((-(e[0]+A.SY*(-p[1])+A.CY*(-p[0])),-(e[1]+A.CY*(-p[1])-A.SY*(-p[0])),p[2]+A.DY)) for p in P]
    chk=T[ob.name].find_nearest(Q[len(Q)//2])[3]*1000
    res=[]
    for n,t in T.items():
        if pn in n or "cushion" in n or "22P-62-13540" in n or "elbow" in n or "oring" in n: continue
        d=min((t.find_nearest(q)[3] or 9) for q in Q[1:-1])*1000-OD[k]/2
        if d<8: res.append((round(d,1),n))
    print(k,"проверка оси (≈%.0f):"%(OD[k]/2),round(chk,1),"зазоры < 8 мм:",sorted(res)[:9])
