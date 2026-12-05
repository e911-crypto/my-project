import numpy as np, sys
sys.argv=['x']; exec(open('/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/armsolve.py').read().split('for k,(E,W)')[0])
from scipy.optimize import least_squares
def solve(E,W,x0,reg):
    E=np.array(E); W=np.array(W)
    r=least_squares(lambda p: np.concatenate([fk(p)[0]-E, fk(p)[1]-W, reg*np.array([p[1],p[2]])]), x0, bounds=([-2.5,-0.3,-1.6,-2.5],[1.0,1.6,2.0,0.05]))
    el,wr=fk(r.x); return r.x, np.linalg.norm(el-E), np.linalg.norm(wr-W)
for nm,(E,W),x0 in [("point",T["point"],[-1.45,0.05,0.0,-0.1]),("hip",T["hip"],[0.3,0.8,0.8,-1.6]),("hip2",((0.40,1.24,-0.02),(0.21,1.07,0.04)),[0.1,0.9,1.2,-1.7])]:
    for reg in (0.0,0.02,0.05):
        x,ee,ew=solve(E,W,x0,reg); print(nm, reg, np.round(x,2), "локоть %.3f кисть %.3f"%(ee,ew))
