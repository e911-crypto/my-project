import sys; sys.path.insert(0,"tools/blender"); import bpy, numpy as np
import hd785_fuel_rails as FR, hd785_eng_injection as H
np.set_printoptions(precision=0,suppress=True)
print("YB",H.YB,"ZP",H.ZP,"ZW",H.ZW,"YP",H.YP); print("COL",{s:[round(c) for c in v] for s,v in H.COL.items()})
for s in (1,-1):
    for n in range(1,7):
        P=FR.route(s,n); r=FR.radii(P); print(s,n," | ".join("%d %d %d"%tuple(np.round(p)) for p in P),"r",[int(q) for q in r])
        for k in range(1,len(P)-2):
            a,b,d=H.seg(s,n,k); print("     k%d L %.0f  y %.0f..%.0f x %.0f..%.0f z %.0f..%.0f d %s"%(k,(b-a)@d,a[1],b[1],a[0],b[0],a[2],b[2],np.round(d,2)))
