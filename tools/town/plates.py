# Места для номерных знаков 520×112 мм на моделях машин: по карте глубины спереди и сзади ищется самое ровное место у оси машины
import json,struct,glob,sys,numpy as np
D={5126:np.float32,5123:np.uint16,5125:np.uint32,5121:np.uint8}; K={'VEC4':4,'VEC3':3,'VEC2':2,'SCALAR':1}; G=0.01
def load(p):
    d=open(p,'rb').read(); n=struct.unpack('<I',d[12:16])[0]; j=json.loads(d[20:20+n]); b=d[28+n:]
    def acc(i):
        a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); k=K[a['type']]; t=D[a['componentType']]; st=v.get('byteStride',0); w=k*np.dtype(t).itemsize
        if st and st!=w: r=np.frombuffer(b,np.uint8,(a['count']-1)*st+w,o); ii=(np.arange(a['count'])[:,None]*st+np.arange(w)[None]); return np.frombuffer(r[ii].tobytes(),t).reshape(-1,k)
        return np.frombuffer(b,t,a['count']*k,o).reshape(-1,k)
    def loc(nd):
        if 'matrix' in nd: return np.array(nd['matrix'],float).reshape(4,4).T
        M=np.eye(4); x,y,z,w=nd.get('rotation',[0,0,0,1]); s=nd.get('scale',[1,1,1]); R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]); M[:3,:3]=R*np.array(s); M[:3,3]=nd.get('translation',[0,0,0]); return M
    T=[]
    def walk(i,P):
        nd=j['nodes'][i]; M=P@loc(nd)
        if 'mesh' in nd:
            for p in j['meshes'][nd['mesh']]['primitives']:
                v=acc(p['attributes']['POSITION']).astype(float); ix=acc(p['indices']).reshape(-1) if 'indices' in p else np.arange(len(v)); T.append((v@M[:3,:3].T+M[:3,3])[ix].reshape(-1,3,3))
        for c in nd.get('children',[]): walk(c,M)
    for r in j['scenes'][j.get('scene',0)]['nodes']: walk(r,np.eye(4))
    return np.concatenate(T)
def depth(T,sg):
    H=np.full((130,80),-1e9)      # y 0…1,3; x −0,4…0,4
    t=T[(np.abs(T[:,:,0]).min(1)<0.42)&(T[:,:,1].min(1)<1.3)]; z=t[:,:,2]*sg; L=z.max(); t=t[z.max(1)>L-0.55]
    for q in t:
        x=q[:,0]/G+40-0.5; y=q[:,1]/G-0.5; z=q[:,2]*sg; a,b=int(max(0,np.ceil(x.min()))),int(min(79,np.floor(x.max()))); c,d=int(max(0,np.ceil(y.min()))),int(min(129,np.floor(y.max())))
        if a>b or c>d: continue
        X,Y=np.meshgrid(np.arange(a,b+1),np.arange(c,d+1)); den=(y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
        if abs(den)<1e-9: continue
        u=((y[1]-y[2])*(X-x[2])+(x[2]-x[1])*(Y-y[2]))/den; v=((y[2]-y[0])*(X-x[2])+(x[0]-x[2])*(Y-y[2]))/den; w=1-u-v; m=(u>=-1e-6)&(v>=-1e-6)&(w>=-1e-6); Z=u*z[0]+v*z[1]+w*z[2]; S=H[c:d+1,a:b+1]; S[m]=np.maximum(S[m],Z[m])
    return H,L
for p in sorted(glob.glob(sys.argv[1]+'/*.glb')):
    n=p.split('/')[-1][:-4]; T=load(p); y0=T[:,:,1].min(); T[:,:,1]-=y0; o=[]
    for sg in (1,-1):
        H,L=depth(T,sg); best=None
        for yc in range(32,112):
            P=H[yc-6:yc+6,14:66]; ok=P>-1e8
            if ok.mean()<0.97: continue
            yy,xx=np.mgrid[0:P.shape[0],0:P.shape[1]]; A=np.c_[yy[ok]*G,np.ones(ok.sum())]; k,_,_,_=np.linalg.lstsq(A,P[ok],rcond=None); r=P[ok]-A@k; e=np.abs(r).max(); tilt=np.degrees(np.arctan(k[0]))
            s=e+abs(tilt)*0.0006+max(0,(L-P[ok].max())-0.12)*0.15+(0.02 if yc<36 else 0)
            if best is None or s<best[0]: best=(s,yc*G,float((A@k+r.max()).mean()),tilt,e)
        o.append(best)
    print(n,'низ %.3f'%y0,*['| %s y %.2f z %.3f наклон %.0f° неровность %.0f мм'%('перёд' if i==0 else 'зад',b[1]+y0,b[2]*(1 if i==0 else -1),b[3],b[4]*1000) if b else '| —' for i,b in enumerate(o)],flush=True)
