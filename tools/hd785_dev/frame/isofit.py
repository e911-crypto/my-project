"""изометрия рис. 441: калибровка по точкам, координаты которых сняты с листа 9JY03222 (и проверка, что проекция — чистая изометрия)"""
import numpy as np
P=[((-0.607,2.873,-2.635),(961,182)),((0.788,2.873,-2.635),(1110,268)),((-1.594,1.087,5.015),(30,820)),((1.594,1.087,5.015),(371,1015)),((0.80,2.37,-2.01),(1043,370)),((0.788,2.30,-2.83),(1128,329)),((-0.607,2.30,-2.83),(979.5,243.5))]
X=np.array([p[0] for p in P]); U=np.array([p[1] for p in P],float)
c,h=np.cos(np.pi/6),0.5
def rows(X):
    A=[];
    for x,y,z in X: A+= [[c*(x-z),1,0],[h*(x+z)-y,0,1]]
    return np.array(A)
s=np.linalg.lstsq(rows(X),U.ravel(),rcond=None)[0]
r=(rows(X)@s-U.ravel()).reshape(-1,2)
if __name__=="__main__":
    print("масштаб %.2f пкс/м, u0 %.1f v0 %.1f"%tuple(s))
    for p,q in zip(P,r): print("  ",p[0],"невязка %.1f %.1f пкс = %.0f мм"%(q[0],q[1],1000*np.hypot(*q)/s[0]))
    # общий аффинный (без условия изометрии): насколько оси отличаются
    B=np.c_[X,np.ones(len(X))]; M=np.linalg.lstsq(B,U,rcond=None)[0].T
    for i,n in enumerate("xyz"): print("  ось",n,"аффинно: %.1f пкс/м, угол %.1f°"%(np.hypot(*M[:,i]),np.degrees(np.arctan2(M[1,i],M[0,i]))))
def proj(X): return (rows(np.atleast_2d(X))@s).reshape(-1,2)
def solve(uv,**k):
    """две координаты по точке рисунка при известной третьей (x=, y= или z=) либо y = a + b·z (line=(a,b))"""
    a=(uv[0]-s[1])/s[0]/c; b=(uv[1]-s[2])/s[0]          # x − z = a ; (x+z)/2 − y = b
    if 'y' in k: S=2*(b+k['y']); return np.array([(a+S)/2,k['y'],(S-a)/2])
    if 'z' in k: x=a+k['z']; return np.array([x,(x+k['z'])/2-b,k['z']])
    if 'x' in k: z=k['x']-a; return np.array([k['x'],(k['x']+z)/2-b,z])
    A,B=k['line']; z=(b+A-a/2)/(1-B); return np.array([a+z,A+B*z,z])     # (a+2z)/2 − A − Bz = b
