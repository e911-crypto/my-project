"""Камера фото кузова снизу (ref_body.jpg, 992×1021), подобрана по силуэту модели + 3 опорным точкам (cam_fit3.json).
Координаты машины (Godot): x — влево (сторона кабины, на фото — СПРАВА), y — вверх, z — вперёд. Метры.
  python3 camtool.py proj x y z            -> u v (пиксели фото)
  python3 camtool.py back u v y=2.5        -> точка на плоскости y=const (или x=..., z=...)
Погрешность камеры ~5–20 px (оценка по опорным точкам)."""
import numpy as np, math, json, sys, os
W, H = 992, 1021
p = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cam_fit3.json')))['p']
def basis(p=p):
    tx,ty,tz,dist,az,el,roll,f=p
    T=np.array([tx,ty,tz]); C=T+dist*np.array([math.cos(math.radians(el))*math.sin(math.radians(az)), math.sin(math.radians(el)), math.cos(math.radians(el))*math.cos(math.radians(az))])
    fw=(T-C); fw/=np.linalg.norm(fw); rt=np.cross(fw,[0,1.0,0]); rt/=np.linalg.norm(rt); up=np.cross(rt,fw)
    r=math.radians(roll); return C,fw,rt*math.cos(r)+up*math.sin(r),-rt*math.sin(r)+up*math.cos(r),f
C,FW,RT,UP,F=basis()
def proj(P):
    P=np.asarray(P,float)-C; z=P@FW; return np.array([W/2+F*(P@RT)/z, H/2-F*(P@UP)/z])
def back(u,v,axis,val):
    d=FW*F+RT*(u-W/2)-UP*(v-H/2); d/=np.linalg.norm(d); a='xyz'.index(axis); t=(val-C[a])/d[a]; return C+t*d
if __name__=='__main__':
    if sys.argv[1]=='proj':
        print(*np.round(proj([float(a) for a in sys.argv[2:5]]),1))
    else:
        ax,val=sys.argv[4].split('='); print(*np.round(back(float(sys.argv[2]),float(sys.argv[3]),ax,float(val)),3))
