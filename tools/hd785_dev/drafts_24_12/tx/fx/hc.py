import bpy,os,numpy as np
with bpy.data.libraries.load(os.environ["R"]+"/tx/fx/rs.blend") as (a,b): b.objects=[n for n in a.objects if n.startswith(("hose_overflow","clip@04434-51410","clamp@","tee@561-03-81340","hose@561-03-83180","collar"))]
for o in sorted(b.objects,key=lambda q:q.name):
    v=np.array([(o.matrix_basis@k.co)[:] for k in o.data.vertices])
    if o.name.startswith("hose_overflow"):
        for y in (3.0,2.9,2.8,2.74,2.7,2.6,2.527,2.45,2.4,2.3,2.25,2.2,2.18,2.1,2.0,1.9):
            w=v[abs(v[:,2]-y)<0.012]; print("ИТОГ рукав y %.3f x %.4f…%.4f z %.3f…%.3f"%(y,w[:,0].min(),w[:,0].max(),-w[:,1].max(),-w[:,1].min()))
    else: print("ИТОГ",o.name[:44],np.round(v.min(0),3),np.round(v.max(0),3))
