import bpy, os, math, numpy as np
from mathutils import Vector as V
import hd785_radiator as R, hd785_coolant_pipes as CP
print("RC",[round(q,4) for q in R.RC],"AXF",[round(q,4) for q in R.AXF],"T_SH",R.T_SH,"R_NET",R.R_NET,"R_RING",R.R_RING,"R_DISC",R.R_DISC)
for q in CP.post_ends():
    p=q-R.SHIFT-R.RC; print("столбик конец u %.4f v %.4f s %.4f"%(p.x,p.dot(R.AXU),-p.dot(R.AXF)),"R %.4f угол %.1f"%(math.hypot(p.x,p.dot(R.AXU)),math.degrees(math.atan2(p.dot(R.AXU),p.x))),"L",CP.L_POST)
f=os.environ["R"]+"/tx/xo/fr19.blend"
with bpy.data.libraries.load(f) as (a,b): b.objects=[n for n in a.objects if n.startswith("shroud@") or n.startswith("net@561-03-84111") or n.startswith("net@561-03-84131")]
from mathutils.bvhtree import BVHTree
T={}
for o in b.objects:
    v=[V((q.co.x,q.co.z,-q.co.y)) for q in o.data.vertices]; T[o.name]=(v,BVHTree.FromPolygons(v,[tuple(p.vertices) for p in o.data.polygons]),o)
sh=[k for k in T if k.startswith("shroud")][0]
for k in T:
    if k==sh: continue
    P=set()
    for i,j in T[k][1].overlap(T[sh][1]):
        c=T[k][2].data.polygons[i].center; m=V((c.x,c.z,-c.y))-R.SHIFT-R.RC; c2=T[sh][2].data.polygons[j].center; m2=V((c2.x,c2.z,-c2.y))-R.SHIFT-R.RC
        P.add((round(math.hypot(m.x,m.dot(R.AXU)),2),round(math.degrees(math.atan2(m.dot(R.AXU),m.x))),round(-m.dot(R.AXF),3),"|",round(m2.x,2),round(m2.dot(R.AXU),2),round(-m2.dot(R.AXF),3)))
    print(k,len(P)); [print("   ",q) for q in sorted(P)[:14]]
