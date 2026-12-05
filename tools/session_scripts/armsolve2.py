import numpy as np
from scipy.optimize import least_squares
S=np.array([0.20054,1.47803,0.01728]); U=np.array([0.023617,-0.269948,0.0]); F=np.array([0.038971,-0.277292,0.0])
def Rx(a): c,s=np.cos(a),np.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def Ry(a): c,s=np.cos(a),np.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def Rz(a): c,s=np.cos(a),np.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def fk(p):
    fl,ab,sw,e=p; R=Ry(-sw)@Rx(fl)@Rz(ab); el=S+R@U; wr=el+R@Rx(e)@F; return el,wr
T={ # левая рука; для правой — зеркально (те же углы)
 "rub":((0.21,1.19,0.13),(0.035,1.24,0.33)),
 "rub_up":((0.21,1.21,0.14),(0.035,1.28,0.33)),
 "blow":((0.20,1.24,0.16),(0.045,1.47,0.25)),
 "watch":((0.22,1.17,0.10),(0.06,1.29,0.33)),
 "neck":((0.34,1.60,0.12),(0.08,1.56,-0.07)),
 "helmet":((0.36,1.56,0.12),(0.10,1.73,0.17)),
}
for k,(E,W) in T.items():
    E=np.array(E); W=np.array(W); best=None
    for x0 in ([-0.3,0.1,0.3,-1.2],[-1.45,0.05,0.0,-0.1],[0.2,0.5,1.0,-1.5],[0.0,0.2,1.2,-1.8],[-0.2,0.3,-0.5,-1.0],[-2.0,0.6,0.3,-1.8],[-1.2,1.0,0.6,-2.2]):
        r=least_squares(lambda p: np.concatenate([fk(p)[0]-E, fk(p)[1]-W, 0.02*np.array([p[1],p[2]])]), x0, bounds=([-3.0,-0.3,-1.6,-2.6],[1.0,2.2,2.0,0.05]))
        if best is None or r.cost<best.cost: best=r
    el,wr=fk(best.x)
    print('"%s": [%.2f, %.2f, %.2f, %.2f]  локоть %.3f кисть %.3f' % (k,*best.x, np.linalg.norm(el-E), np.linalg.norm(wr-W)))
