import bpy,sys,math,json,os
import mlib; M=mlib.std_mats()
import hd785_hyd_lib as H, hd785_hyd_crossover as X, steer_kin as K
H.mats(M)
from mathutils import Vector
d=float(sys.argv[1]); H_JS=[k for k in dir(H) if isinstance(getattr(H,k),str) and "hyd_hoses.json" in getattr(H,k)]
print("Р путь",H_JS)
import shutil; tmp=os.environ["R"]+"/tx/xo/ext_%s.json"%sys.argv[1]; shutil.copy(os.environ["R"]+"/tx/xo/hyd_hoses_keep.json",tmp)
for k in H_JS: setattr(H,k,tmp)
class Obj: pass
r=K.Rig.__new__(K.Rig); r.F0={s:K.cyl_frame(s,K.CYL[s]) for s in "LR"}; r.T0={s:K.tie_frame(s,K.CI[s],K.TIE[s]) for s in "LR"}
mv,out=r.moves(math.radians(d))
for (sx,k),p in list(X.FL_P.items()): X.FL_P[sx,k]=tuple(K.G(mv["BAR_"+("L" if sx>0 else "R")]@K.Bv(p)))
c=bpy.data.collections.new("c"); bpy.context.scene.collection.children.link(c); X.build_crossover(c,M)
J=json.load(open(tmp))
for k in J:
    if k.startswith("xover"): print("Р",d,k,J[k].get("rep"))
