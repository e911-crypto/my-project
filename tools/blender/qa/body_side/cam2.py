import cv2, numpy as np, json, sys
from scipy.optimize import least_squares
from cam import circle, proj, R_RIM
P='/home/user/my-project/docs/reference/hd785_site/'
XSIDE=2.584
def ymask(im):
    hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
    return ((hsv[...,0]>12)&(hsv[...,0]<38)&(hsv[...,1]>70)&(hsv[...,2]>70))
def top_edge(name):
    im=cv2.imread(P+name+'.jpg'); m=ymask(im)
    cols=range(860,1790,10) if name.startswith('2_left') else range(160,1150,10)
    pts=[]
    for c in cols:
        col=m[300:700,c]
        # первая строка, после которой ≥ 15 жёлтых подряд
        run=0
        for i,v in enumerate(col):
            run=run+1 if v else 0
            if run>=15: pts.append((c,300+i-14)); break
    return np.array(pts,float)
def rays(p,uv):
    f,rv,tv=p[0],p[1:4],p[4:7]
    Rm,_=cv2.Rodrigues(rv); C=-Rm.T@tv
    d=np.stack([(uv[:,0]-1008)/f,(uv[:,1]-756)/f,np.ones(len(uv))],1)@Rm
    return C,d
def on_plane_x(p,uv,x0):
    C,d=rays(p,uv); t=(x0-C[0])/d[:,0]
    return C+d*t[:,None]
def solve(name,side,ffix=None):
    d=json.load(open('rims.json'))[name]
    rims=d['rims'][:2]
    idx=sorted(range(2),key=lambda i:rims[i]['ellipse'][0][0])
    order=idx if name.startswith('2_left') else idx[::-1]
    pts=[np.load(f'{name}_rim{i}.npy') for i in order]
    C3=[circle(side*2.41,2.85),circle(side*2.444,-2.10)]
    te=top_edge(name)
    def res(p):
        if ffix: p=np.concatenate([[ffix],p[1:]])
        out=[]
        for P2,Cc in zip(pts,C3):
            q=proj(p,Cc)
            out.append(np.linalg.norm(P2[:,None,:]-q[None,:,:],axis=2).min(1))
        X=on_plane_x(p,te,side*XSIDE)
        out.append((X[:,1]-4.295)*150*3)     # вес: 1 см = 4,5
        return np.concatenate(out)
    p0=np.load(name+'_cam.npy')
    best=None
    for f0 in ([ffix] if ffix else (800,1456,2000,2912,4000)):
        q0=p0.copy()
        # масштабируем расстояние под f0
        Rm,_=cv2.Rodrigues(q0[1:4]); C=-Rm.T@q0[4:7]
        Cn=C.copy(); Cn[0]=side*(2.41+(abs(C[0])-2.41)*f0/q0[0]); q0[4:7]=-Rm@Cn; q0[0]=f0
        r=least_squares(res,q0,loss='soft_l1',f_scale=2.0)
        x=r.x.copy()
        if ffix: x[0]=ffix
        rms=np.sqrt(np.mean(r.fun**2))
        Rm,_=cv2.Rodrigues(x[1:4]); C=-Rm.T@x[4:7]
        Xt=on_plane_x(x,te,side*XSIDE)
        print(name,'f0',f0,'-> f %.0f rms %.2f cam %s  top y %.3f..%.3f z %.2f..%.2f'%(x[0],rms,np.round(C,2),Xt[:,1].min(),Xt[:,1].max(),Xt[:,2].min(),Xt[:,2].max()))
        if best is None or rms<best[0]: best=(rms,x)
    np.save(name+'_cam2.npy',best[1]); return best[1]
if __name__=='__main__':
    solve('2_left_IMG_1621',1); solve('4_right_IMG_1619',-1)
