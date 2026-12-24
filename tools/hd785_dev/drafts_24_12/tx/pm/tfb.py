import bpy, bmesh, sys
import hd785_frame_v3 as F, hd785_frame_dims as D
from mathutils.bvhtree import BVHTree
def info(n,m):
    V=[v.co for v in m.verts]; op=sum(len(e.link_faces)!=2 for e in m.edges); print(n,"верш",len(V),"габарит",[round(min(v[i] for v in V),4) for i in range(3)],[round(max(v[i] for v in V),4) for i in range(3)],"открытых",op,"кг %.1f"%(m.calc_volume()*7850))
for s in (1,-1): info("внутр %+d"%s,F.tx_front_bracket(s)); info("наруж %+d"%s,F.tx_front_outer(s))
print({k:round(v,4) for k,v in D.HP_X.items()})
