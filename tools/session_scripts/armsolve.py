import numpy as np
from scipy.optimize import least_squares
S=np.array([0.20054,1.47803,0.01728]); U=np.array([0.023617,-0.269948,0.0]); F=np.array([0.038971,-0.277292,0.0])
def Rx(a): c,s=np.cos(a),np.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def Ry(a): c,s=np.cos(a),np.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def Rz(a): c,s=np.cos(a),np.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def fk(p):  # левая рука (sg=+1): поворот плеча = Ry(-swing)·Rx(flex)·Rz(abd); локоть Rx(elbow)
    fl,ab,sw,e=p; R=Ry(-sw)@Rx(fl)@Rz(ab)
    el=S+R@U; wr=el+R@Rx(e)@F; return el,wr
T={ # цели (левая рука, персонаж смотрит в +z, левая сторона +x)
 "beat":((0.22,1.23,0.10),(0.12,1.21,0.36)),
 "beat2":((0.21,1.22,0.11),(0.09,1.21,0.37)),
 "open":((0.30,1.23,0.10),(0.42,1.21,0.35)),
 "point":((0.24,1.44,0.27),(0.27,1.45,0.55)),
 "shrug":((0.25,1.22,0.04),(0.43,1.21,0.21)),
 "hip":((0.41,1.25,-0.06),(0.21,1.07,0.03)),
 "crossL":((0.17,1.22,0.15),(-0.10,1.27,0.20)),
 "crossR":((0.17,1.20,0.13),(-0.10,1.23,0.16)),
}
for k,(E,W) in T.items():
    E=np.array(E); W=np.array(W)
    best=None
    for x0 in ([-0.3,0.1,0.3,-1.2],[-1.0,0.3,0.0,-0.3],[0.2,0.5,1.0,-1.5],[0.0,0.2,1.2,-1.8],[-0.2,0.3,-0.5,-1.0]):
        r=least_squares(lambda p: np.concatenate([fk(p)[0]-E, fk(p)[1]-W]), x0, bounds=([-2.5,-0.3,-1.6,-2.5],[1.0,1.6,2.0,0.05]))
        if best is None or r.cost<best.cost: best=r
    el,wr=fk(best.x)
    print("%-7s flex=%6.2f abd=%5.2f swing=%5.2f elbow=%5.2f | ошибка локоть %.3f кисть %.3f" % (k,*best.x, np.linalg.norm(el-E), np.linalg.norm(wr-W)))
print("--- с регуляризацией (естественные углы: меньше отведение и поворот)")
for k,(E,W) in T.items():
    E=np.array(E); W=np.array(W); best=None
    for x0 in ([-0.3,0.1,0.3,-1.2],[-1.45,0.05,0.0,-0.1],[0.2,0.5,1.0,-1.5],[0.0,0.2,1.2,-1.8],[-0.2,0.3,-0.5,-1.0]):
        r=least_squares(lambda p: np.concatenate([fk(p)[0]-E, fk(p)[1]-W, 0.006*np.array([p[1],p[2]])]), x0, bounds=([-2.5,-0.3,-1.6,-2.5],[1.0,1.6,2.0,0.05]))
        if best is None or r.cost<best.cost: best=r
    el,wr=fk(best.x)
    print("%-7s [%5.2f, %5.2f, %5.2f, %5.2f] | ошибка локоть %.3f кисть %.3f" % (k,*best.x, np.linalg.norm(el-E), np.linalg.norm(wr-W)))
