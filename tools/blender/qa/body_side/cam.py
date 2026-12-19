import cv2, numpy as np, json, sys
from scipy.optimize import least_squares
R_RIM=0.724
# 3D: x поперёк (+ к камере), y вверх, z вперёд
def circle(xc,zc,r=R_RIM,n=180,yc=1.345):
    a=np.linspace(0,2*np.pi,n,endpoint=False)
    return np.stack([np.full(n,xc),yc+r*np.sin(a),zc+r*np.cos(a)],1)
def proj(p,X):
    f,rv,tv=p[0],p[1:4],p[4:7]
    Rm,_=cv2.Rodrigues(rv)
    Xc=X@Rm.T+tv
    return np.stack([f*Xc[:,0]/Xc[:,2]+1008, f*Xc[:,1]/Xc[:,2]+756],1)
def solve(name,side):
    d=json.load(open('rims.json'))[name]
    rims=d['rims'][:2]
    # переднее колесо: слева на 2_left, справа на 4_right
    rims=sorted(range(2),key=lambda i:rims[i]['ellipse'][0][0])
    order=rims if name.startswith('2_left') else rims[::-1]   # [front, rear]
    pts=[np.load(f'{name}_rim{i}.npy') for i in order]
    XF_,XR_=side*2.41,side*2.444
    C=[circle(XF_,2.85),circle(XR_,-2.10)]
    def res(p):
        out=[]
        for P2,C3 in zip(pts,C):
            q=proj(p,C3)
            dd=np.linalg.norm(P2[:,None,:]-q[None,:,:],axis=2).min(1)
            out.append(dd)
        return np.concatenate(out)
    best=None
    for f0 in (800,1200,1500,2000,2800):
        # начальная поза: камера сбоку на расстоянии D, смотрит вдоль -x*side
        D=f0*4.95/740.0
        # оси камеры: x_cam вправо, y_cam вниз, z_cam вперёд
        zc=np.array([-side,0,0.]); xc=np.array([0,0,side*1.0]) if False else None
        # для вида слева (камера на +x): вправо на снимке = -z? на 2_left перед слева => вправо = -z
        right=np.array([0,0,-1.]) if name.startswith('2_left') else np.array([0,0,1.])
        down=np.array([0,-1.,0])
        fwd=np.cross(right,down)
        Rm=np.stack([right,down,fwd])
        campos=np.array([side*(2.4+D),1.5,0.4])
        if np.dot(fwd,-campos+np.array([side*2.4,1.5,0.4]))<0: print('fwd sign?',fwd)
        tv=-Rm@campos
        rv,_=cv2.Rodrigues(Rm)
        p0=np.concatenate([[f0],rv[:,0],tv])
        r=least_squares(res,p0,loss='soft_l1',f_scale=2.0)
        rms=np.sqrt(np.mean(r.fun**2))
        if best is None or rms<best[0]: best=(rms,r.x)
        print(name,'f0',f0,'-> f',round(r.x[0],1),'rms',round(rms,2))
    rms,p=best
    Rm,_=cv2.Rodrigues(p[1:4]); campos=-Rm.T@p[4:7]
    print(name,'BEST f',round(p[0],1),'cam pos',np.round(campos,3),'rms',round(rms,2))
    np.save(name+'_cam.npy',p)
    return p
if __name__=='__main__':
    solve('2_left_IMG_1621',1); solve('4_right_IMG_1619',-1)
