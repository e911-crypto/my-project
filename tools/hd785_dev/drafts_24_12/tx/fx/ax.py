import bpy,os,numpy as np
with bpy.data.libraries.load(os.environ["R"]+"/tx/fx/rs.blend") as (a,b): b.objects=[n for n in a.objects if n.startswith(("hose_overflow","hose@561-03-83180","hose@09483-10408"))]
A={}
for o in b.objects:
    v=np.array([k.co[:] for k in o.data.vertices]); A[o.name[:14]]=v
h,g=A["hose_overflow@"],A["hose@561-03-83"]
from scipy.spatial import cKDTree
d,i=cKDTree(h).query(g); 
for y in np.arange(2.66,3.09,0.04):
    q=abs(g[:,2]-y)<0.012
    if q.any(): j=np.argmin(np.where(q,d,9)); w=g[q]; W=h[abs(h[:,2]-y)<0.012]; print("ИТОГ y %.2f зазор %.1f  22: x %.4f z %.4f | 23: x %.4f z %.4f"%(y,d[j]*1000,(w[:,0].min()+w[:,0].max())/2,-(w[:,1].min()+w[:,1].max())/2,(W[:,0].min()+W[:,0].max())/2,-(W[:,1].min()+W[:,1].max())/2))
k=A["hose@09483-104"]
for y in (3.36,3.38,3.40,3.41,3.42,3.44):
    w=k[abs(k[:,2]-y)<0.004]
    if len(w): print("ИТОГ 25 y",y,np.round(w.min(0),4),np.round(w.max(0),4))
