import bpy,os,numpy as np,sys
import hd785_frame_v3 as F, hd785_frame_dims as D
q=np.load(os.environ["R"]+"/tx/ac/cg_c7.npz"); X,T=q["X"],q["F"]; fn=F.tower_fn(False)
print("вершины: поле 99%% %.2f макс %.2f"%tuple(np.percentile(np.abs(fn(X))*1e3,[99,100])))
C=X[T].mean(1); v=fn(C)*1e3
for bz,by,br,bh in D.TOWER_BOSSES+D.acc_bosses(1):
    m=(np.hypot(C[:,2]-bz,C[:,1]-by)<br+0.02)&(C[:,0]>0.75); k=np.argsort(-np.abs(v[m]))[:3]; I=np.where(m)[0][k]
    print("z %.3f y %.3f гр %d худшие:"%(bz,by,m.sum())," | ".join("%.1f @ %.3f %.3f %.3f L%.0f"%(v[i],*C[i],1e3*max(np.linalg.norm(X[T[i][a]]-X[T[i][b]]) for a,b in ((0,1),(1,2),(2,0)))) for i in I))
