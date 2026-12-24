import cv2,numpy as np,glob,json
D='/home/user/my-project/docs/reference/hd785_customer/'; O='/tmp/claude-0/s/980377828174/scratchpad/w520/show/'
def edge(g,p,q,mode,w=14,n=160,t0=.06,t1=.94):
    """mode: 'line' — пик яркости, 'up'/'dn' — перепад вдоль нормали (слева направо от p к q, нормаль вправо-вниз)"""
    p,q=np.float64(p),np.float64(q); d=(q-p)/np.linalg.norm(q-p); nn=np.array([-d[1],d[0]]); P=[]
    for t in np.linspace(t0,t1,n):
        c=p+(q-p)*t; s=np.arange(-w,w+.01,.25); X=(c[0]+nn[0]*s).astype(np.float32); Y=(c[1]+nn[1]*s).astype(np.float32)
        v=cv2.remap(g,X[None],Y[None],cv2.INTER_LINEAR)[0]; v=np.convolve(v,np.ones(5)/5,'same')[4:-4]; ss=s[4:-4]
        u=v if mode=='line' else np.gradient(v)*(1 if mode=='up' else -1); k=int(np.argmax(u)); P.append(c+nn*ss[k])
    P=np.float32(P)
    for it in range(4):
        vx,vy,x0,y0=cv2.fitLine(P,cv2.DIST_HUBER,0,.01,.01).ravel(); r=np.abs((P[:,0]-x0)*vy-(P[:,1]-y0)*vx); P=P[r<max(1.0,2*np.median(r))]
    return np.array([vx,vy,x0,y0]),len(P),float(np.median(r))
def X_(a,b):
    A=np.array([[a[0],-b[0]],[a[1],-b[1]]]); t=np.linalg.solve(A,[b[2]-a[2],b[3]-a[3]]); return np.array([a[2]+a[0]*t[0],a[3]+a[1]*t[0]])
def quad(g,Q,modes,w=14):
    L=[]
    for i in range(4):
        l,n,r=edge(g,Q[i],Q[(i+1)%4],modes[i],w); L.append(l); print('   сторона',i,'точек',n,'разброс %.2f'%r)
    return np.float32([X_(L[3],L[0]),X_(L[0],L[1]),X_(L[1],L[2]),X_(L[2],L[3])])
def asp(q,f):
    H=cv2.getPerspectiveTransform(np.float32([(0,0),(1,0),(1,1),(0,1)]),q); K=np.array([[f,0,1008],[0,f,756],[0,0,1.]]); A=np.linalg.inv(K)@H; a,b=np.linalg.norm(A[:,0]),np.linalg.norm(A[:,1]); return a/b,A[:,0]@A[:,1]/a/b
def load(k): return cv2.cvtColor(cv2.imread(glob.glob(D+'IMG_%s_*'%k)[0]),cv2.COLOR_BGR2GRAY).astype(np.float32)
if __name__=='__main__':
    s=1.0; out={}
    J={'1781t':[(757,513),(1703,541),(1716,1019),(713,961)],'1779t':None,'1778t':[(797,590),(1404,554),(1400,920),(796,874)],'1780t':[(328,758),(1153,656),(1186,1090),(303,1140)]}
    for k,q in J.items():
        if q is None: continue
        g=load(k[:4]); print(k); r=quad(g,q,['line']*4,10); out[k]=r.tolist(); print('  углы',np.round(r,1).tolist()); print('  ш/в',[(f,'%.3f'%asp(r,f)[0],'%.3f'%asp(r,f)[1]) for f in (1430,1500,1550)])
    json.dump(out,open(O+'ep_quads.json','w'))
