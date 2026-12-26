# Камера снимка салона Hilux (праворульный, зеркально): точки пикселя -> лист торпедо
import numpy as np
from scipy.optimize import least_squares
W,H=1920,1080
def proj(p,c):      # c: x,y,z, наклон, разворот, крен, f
    e=np.array(c[:3]); a,b,g=np.radians(c[3:6]); F=np.array([np.sin(b)*np.cos(a),-np.sin(a),np.cos(b)*np.cos(a)]); R=np.array([np.cos(b),0,-np.sin(b)]); U=np.cross(F,R)*1.; U=U if U[1]>0 else -U
    R2=R*np.cos(g)+U*np.sin(g); U2=U*np.cos(g)-R*np.sin(g); d=np.asarray(p,float)-e; z=d@F; return np.stack([W/2+c[6]*(d@R2)/z,H/2-c[6]*(d@U2)/z],-1)
def ray(px,c):
    e=np.array(c[:3]); a,b,g=np.radians(c[3:6]); F=np.array([np.sin(b)*np.cos(a),-np.sin(a),np.cos(b)*np.cos(a)]); R=np.array([np.cos(b),0,-np.sin(b)]); U=np.cross(F,R); U=U if U[1]>0 else -U
    R2=R*np.cos(g)+U*np.sin(g); U2=U*np.cos(g)-R*np.sin(g); q=np.asarray(px,float); return e,F+((q[...,0:1]-W/2)*R2-(q[...,1:2]-H/2)*U2)/c[6]
if __name__=="__main__":
    for f in (960/np.tan(np.radians(28.2)),540/np.tan(np.radians(28.2))):
        for s in (1,-1):
            c=[.12,1.318,-.62,10.5,s*5.3,0,f]; print(round(f),s,"экран",proj([[-.108,1.204,.662],[.108,1.204,.662],[.108,1.080,.682],[-.108,1.080,.682]],c).round().tolist(),"дефлектор",proj([[-.724,1.16,.76]],c).round().tolist(),"руль",proj([[.385,1.150,.520]],c).round().tolist())
