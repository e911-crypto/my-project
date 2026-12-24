import bpy,sys,os,time,numpy as np
import hd785_frame_v3 as F, hd785_sdf as SD
st,ang,tag=float(sys.argv[1]),float(sys.argv[2]),sys.argv[3]; fn=F.tower_fn(tag[0]=="R"); k=1e3; fm=lambda P: fn(np.asarray(P,float)/k)*k
t=time.time(); X,Q=SD.cast_np(fm,(F._sb["xb"]-0.012-3.7e-5,0.79-3.7e-5,1.74-3.7e-5),(1.57,3.15,3.24),st,log="башня %s"%tag,ang=ang)
C=X[Q].mean(1); v=np.abs(fm(C*k)); print(tag,"с",round(time.time()-t),"вершин",len(X),"граней",len(Q),"поле в центрах граней: 99%% %.2f макс %.2f мм"%(np.percentile(v,99),v.max()))
np.savez(os.environ["R"]+"/tx/ac/cg_%s.npz"%tag,X=X,F=Q)
