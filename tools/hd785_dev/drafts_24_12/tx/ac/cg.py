import bpy,sys,os,time,numpy as np
import hd785_frame_v3 as F, hd785_sdf as SD, hd785_frame_dims as D
rt=sys.argv[1]=="R"; st=float(sys.argv[2]); fn=F.tower_fn(rt); k=1e3; fm=lambda P: fn(np.asarray(P,float)/k)*k
t=time.time()
for bz,by,br,bh in D.TOWER_BOSSES+D.acc_bosses(-1 if rt else 1):
    xs=D.TOWER_XO if by>2.2 else float(F.tower_out(np.array([by]),np.array([bz]))[0]); xt=bh if bh>0.5 else xs+bh
    a=np.linspace(0,2*np.pi,24,endpoint=False); r=br-0.008
    P=np.r_[[(xt,by,bz)],np.c_[np.full(24,xt),by+r*np.cos(a),bz+r*np.sin(a)]]; v=fm(P*k); print("бобышка z %.3f y %.3f R %.0f торец %.3f над стенкой %.1f мм | поле на торце %.2f…%.2f мм"%(bz,by,br*1e3,xt,(xt-xs)*1e3,v.min(),v.max()))
if st>0:
    X,Q=SD.cast_np(fm,(F._sb["xb"]-0.012-3.7e-5,0.79-3.7e-5,1.74-3.7e-5),(1.57,3.15,3.24),st,log="башня "+sys.argv[1]); print("с",round(time.time()-t),"вершин",len(X)); np.savez(os.environ["R"]+"/tx/ac/cg_%s.npz"%sys.argv[1],X=X,F=Q)
