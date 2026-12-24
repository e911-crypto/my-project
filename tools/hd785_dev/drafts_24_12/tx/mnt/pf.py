# площадки насосов: торец крышки (лучи вдоль u) вокруг центра на R 70…95 и детали, которые там стоят
import bpy, os, numpy as np, math
from mathutils import Vector
import hd785_tc_internals as I, hd785_tx_housing as H, hd785_pto_pumps as PP
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/tc/tc2.blend"); bpy.context.view_layer.update(); d=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
print("U_PAD0",I.U_PAD0,"R_PADH",I.R_PADH,"PP.U_FACE",PP.U_FACE)
for key,k in PP.PADS.items():
    v,w=H.PUMPS[k]; res={}
    for r in (62,70,80,90,96):
        for a in range(0,360,30):
            y,x=v+r/1e3*math.cos(math.radians(a)),w+r/1e3*math.sin(math.radians(a)); ok,p,n,i,o,m=sc.ray_cast(d,Vector((-0.75,-x,y)),Vector((1,0,0)))
            if ok: res.setdefault((o.name.split("@F")[0][:34],round(p.x*1e3,1)),[]).append((r,a))
    print(key,(v,w)); [print("   ",n,u,len(q),"напр.",q[:3]) for (n,u),q in sorted(res.items(),key=lambda t:-len(t[1]))[:7]]
