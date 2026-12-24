import os,io,contextlib,numpy as np
from scipy.optimize import least_squares
R=os.environ["R"]; g={}
with contextlib.redirect_stdout(io.StringIO()): exec(open(R+"/tx/ac/fity.py").read(),g)
res=g["res"]; A=21.3
for sb in (5,8,12):
    def f(v):
        r=[]
        for k,sg in enumerate((-1,1)): r+=list(((res(sg,(v[0],v[1],v[2],A))-v[3+2*k:5+2*k])/9.0).ravel())
        t=np.mean(v[:3]); return np.r_[r,(v[:3]-t)/sb,v[3:]/8.0]
    q=least_squares(f,[18,18,18,0,0,0,0],loss="soft_l1"); C=np.linalg.inv(q.jac.T@q.jac); print("связь каталога ±%d: dx %.1f±%.1f dz %.1f±%.1f dy %.1f±%.1f"%(sb,*[k for i in range(3) for k in (q.x[i],np.sqrt(C[i,i]))]),q.x[3:].round(0))
